"""The API's first endpoints: signing in, signing out, and who is signed in.

**These are `POST` and not `PUT`.** § The API contract asks for a write to be a
`PUT` addressed by a natural key, and gives the reason: a client cannot tell a
request that never arrived from one whose answer was lost, so it retries, and
only an idempotent write survives that without duplicating data. Signing in
twice creates nothing to duplicate. A session is not a resource, and forcing it
into the shape of one would buy nothing and cost every reader a moment of doubt.
"""

from typing import cast

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.db.models import QuerySet
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    ErrorDetail,
    ValidationError,
)
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from overload.common.conditional import ConditionalMixin

from .email_verification import (
    EmailUnavailable,
    VerificationFailed,
    confirm,
    email_available,
    send_verification,
)
from .models import (
    Invitation,
    User,
    hash_invitation_token,
    new_invitation_token,
)
from .registration import InvitationUnusable, UsernameTaken, register
from .serializers import (
    InvitationSerializer,
    IssuedInvitationSerializer,
    PendingEmailSerializer,
    RegistrationSerializer,
    SignInSerializer,
    UserSerializer,
    VerifyEmailSerializer,
)
from .throttling import (
    InvitationCheckThrottle,
    PendingEmailThrottle,
    RegisterThrottle,
    SignInAddressThrottle,
    SignInHandleHourThrottle,
    SignInHandleMinuteThrottle,
    VerifyEmailThrottle,
)

# One code and one sentence for every way a sign-in can fail. D20 refuses to say
# whether an account exists, and a second code would say it — a client that got
# `unknown_user` for one handle and `wrong_password` for another would have been
# handed the list of who has an account here.
INVALID_CREDENTIALS = "invalid_credentials"


# DRF makes every APIView csrf_exempt and then has SessionAuthentication enforce
# CSRF for requests that are already authenticated. Signing in is the request
# that is not, so without this the endpoint would accept a cross-site POST and
# an attacker could sign a visitor into an account of their choosing.
@method_decorator(csrf_protect, name="dispatch")
class SignInView(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)
    throttle_classes = (
        SignInAddressThrottle,
        SignInHandleMinuteThrottle,
        SignInHandleHourThrottle,
    )

    @extend_schema(
        request=SignInSerializer,
        responses={
            200: UserSerializer,
            400: OpenApiResponse(description="The body was not accepted."),
            401: OpenApiResponse(description="Those credentials do not match."),
            429: OpenApiResponse(description="Too many attempts."),
        },
        summary="Sign in with a username or a verified email address",
    )
    def post(self, request: Request) -> Response:
        """Start a session, and answer with the account it belongs to."""
        credentials = SignInSerializer(data=request.data)
        credentials.is_valid(raise_exception=True)

        user = authenticate(
            request,
            username=credentials.validated_data["username_or_email"],
            password=credentials.validated_data["password"],
        )
        if user is None:
            raise AuthenticationFailed(
                "The credentials do not match an account.",
                code=INVALID_CREDENTIALS,
            )

        # Cycles the session key, so a session fixed by an attacker before the
        # sign-in is not the one the account ends up using.
        login(request, user)
        request.session.set_expiry(settings.OVERLOAD_SESSION_SECONDS)
        return Response(UserSerializer(user).data)


@method_decorator(csrf_protect, name="dispatch")
class SignOutView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        request=None,
        responses={204: OpenApiResponse(description="The session is over.")},
        summary="End the current session",
    )
    def post(self, request: Request) -> Response:
        """Flush the session, so the cookie left in the browser is worthless."""
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


# The client needs a CSRF token before it can post anything, and this is the
# first request it makes. The cookie is set whether or not anybody is signed in,
# so the 401 that greets a cold start is also what makes signing in possible.
@method_decorator(ensure_csrf_cookie, name="dispatch")
class CurrentUserView(ConditionalMixin, generics.RetrieveUpdateAPIView[User]):
    """The account this session belongs to, and the only row it may edit.

    A generic view rather than an APIView, because that is what lets the mixin of
    D24 apply itself: it overrides `retrieve` and `update`, so the `ETag` and the
    preconditions are properties of the view rather than lines somebody
    remembered to write in a handler.
    """

    permission_classes = (IsAuthenticated,)
    serializer_class = UserSerializer
    # PUT only. PATCH would invite the belief that a field left out is somehow
    # exempt from the version the request is claiming, and § The API contract
    # asks for a write that replaces the resource it addresses.
    # RUF012 is suppressed below because it asks for a ClassVar annotation, and
    # Django declares this as an instance variable on View — so mypy refuses the
    # annotation ruff wants. The two disagree, and mypy wins: it is reading
    # Django's own types rather than a general rule about class attributes.
    http_method_names = ["get", "put", "head", "options"]  # noqa: RUF012

    def get_object(self) -> User:
        """Whoever is asking.

        There is no other row reachable from here, which is the strongest form of
        the check § Security asks for: not a filter that could be written wrongly,
        but an address that can only name one person.
        """
        # IsAuthenticated has already refused an anonymous request, which is
        # what makes this narrowing true rather than hopeful.
        return cast(User, self.request.user)

    @extend_schema(
        responses={
            200: UserSerializer,
            304: OpenApiResponse(description="Unchanged since the tag presented."),
            401: OpenApiResponse(description="Nobody is signed in."),
        },
        summary="The account this session belongs to",
    )
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        """Who is signed in, and the preferences the client renders with."""
        return super().get(request, *args, **kwargs)

    @extend_schema(
        request=UserSerializer,
        responses={
            200: UserSerializer,
            400: OpenApiResponse(description="The body was not accepted."),
            401: OpenApiResponse(description="Nobody is signed in."),
            412: OpenApiResponse(description="It changed since it was read."),
            428: OpenApiResponse(description="An If-Match header is required."),
        },
        summary="Replace the profile, if it has not moved since it was read",
    )
    def put(self, request: Request, *args: object, **kwargs: object) -> Response:
        """Write the display name and the preferences of D20's later steps."""
        return super().put(request, *args, **kwargs)


# One code for expired, consumed and unknown alike. Three would tell whoever is
# asking which of the three it was, and there is nothing gained by that.
INVITATION_UNUSABLE = "invitation_unusable"
ALREADY_SIGNED_IN = "already_signed_in"


class InvitationUnusableError(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "That invitation cannot be used."
    default_code = INVITATION_UNUSABLE


class AlreadySignedInError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Sign out before using an invitation."
    default_code = ALREADY_SIGNED_IN


class InvitationsView(generics.ListCreateAPIView[Invitation]):
    """The invitations this account has issued, and the way to issue one.

    `IsAdminUser` is DRF's name for "is_staff", which is the flag D56 uses.
    Nothing here needs `csrf_protect` the way signing in does: these requests are
    authenticated, so `SessionAuthentication` enforces CSRF on them itself.
    """

    permission_classes = (IsAdminUser,)
    serializer_class = InvitationSerializer

    def get_queryset(self) -> QuerySet[Invitation]:
        # Somebody's own invitations and nobody else's, even between two staff
        # accounts: § Security asks for the check against the requesting user
        # rather than for a list filtered by whoever asked nicely.
        # IsAdminUser has already refused an anonymous request, which is what
        # makes this narrowing true rather than hopeful.
        return Invitation.objects.filter(
            issued_by=cast(User, self.request.user)
        ).order_by("-created_at")

    @extend_schema(
        request=None,
        responses={201: IssuedInvitationSerializer},
        summary="Issue an invitation, and read its token this once",
    )
    def post(self, request: Request, *args: object, **kwargs: object) -> Response:
        """Create an invitation and answer with its token.

        The token exists in this response and nowhere else afterwards: what is
        stored is a hash of it (D56). Losing it means issuing another, which
        costs nothing.
        """
        token = new_invitation_token()
        invitation = Invitation.objects.create(
            token_hash=hash_invitation_token(token),
            issued_by=cast(User, request.user),
        )
        invitation.token = token  # type: ignore[attr-defined]
        return Response(
            IssuedInvitationSerializer(invitation).data,
            status=status.HTTP_201_CREATED,
        )


class InvitationView(generics.DestroyAPIView[Invitation]):
    """Revoking one. There is no way to read or edit an invitation: the only
    things worth doing to it are issuing it, using it and taking it back."""

    permission_classes = (IsAdminUser,)
    serializer_class = InvitationSerializer

    def get_queryset(self) -> QuerySet[Invitation]:
        return Invitation.objects.filter(issued_by=cast(User, self.request.user))


class InvitationCheckView(APIView):
    """Whether a link is still good, asked by the person holding it."""

    authentication_classes = ()
    permission_classes = (AllowAny,)
    throttle_classes = (InvitationCheckThrottle,)

    @extend_schema(
        responses={
            200: OpenApiResponse(description="The invitation can be used."),
            404: OpenApiResponse(description="It cannot, and not why."),
            429: OpenApiResponse(description="Too many attempts."),
        },
        summary="Whether an invitation can still be used",
    )
    def get(self, request: Request, token: str) -> Response:
        """Answer with when it expires, or refuse without saying which reason.

        Confirming that a token exists is not a disclosure: whoever is asking is
        holding it. Which of three ways it failed would be.
        """
        invitation = Invitation.objects.filter(
            token_hash=hash_invitation_token(token)
        ).first()
        if invitation is None or not invitation.is_usable:
            raise InvitationUnusableError
        return Response({"expires_at": invitation.expires_at})


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    """Consume an invitation, create the account, and sign it in.

    `csrf_protect` for the same reason as signing in: DRF makes every APIView
    csrf_exempt and leaves the check to SessionAuthentication, which only runs it
    for a request that is already authenticated. This one is not.
    """

    authentication_classes = (SessionAuthentication,)
    permission_classes = (AllowAny,)
    throttle_classes = (RegisterThrottle,)

    @extend_schema(
        request=RegistrationSerializer,
        responses={
            201: UserSerializer,
            400: OpenApiResponse(description="The body was not accepted."),
            404: OpenApiResponse(description="The invitation cannot be used."),
            409: OpenApiResponse(description="Somebody is already signed in."),
            429: OpenApiResponse(description="Too many attempts."),
        },
        summary="Create an account from an invitation",
    )
    def post(self, request: Request) -> Response:
        """Register, and answer with the account, signed in."""
        if request.user.is_authenticated:
            # Consuming a link while signed in would create a second account and
            # swap the session under somebody without saying so.
            raise AlreadySignedInError

        details = RegistrationSerializer(data=request.data)
        details.is_valid(raise_exception=True)

        try:
            user = register(
                details.validated_data["token"],
                details.validated_data["username"],
                details.validated_data["password"],
            )
        except InvitationUnusable as unusable:
            raise InvitationUnusableError from unusable
        except UsernameTaken as taken:
            raise ValidationError(
                {"username": [ErrorDetail("That username is taken.", "username_taken")]}
            ) from taken

        login(request, user)
        request.session.set_expiry(settings.OVERLOAD_SESSION_SECONDS)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


EMAIL_UNAVAILABLE = "email_unavailable"
VERIFICATION_FAILED = "verification_failed"
EMAIL_TAKEN = "email_taken"
# An error code, not a credential — bandit only sees the word in the name.
WRONG_PASSWORD = "wrong_password"  # noqa: S105


class EmailUnavailableError(APIException):
    """D20 asks the application to degrade rather than raise when no provider is
    configured: the email section is unavailable, and says so in a code the
    client can turn into a sentence."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "This instance cannot send email."
    default_code = EMAIL_UNAVAILABLE


class VerificationFailedError(APIException):
    """Not signed by us, expired, or no longer the address being waited on. One
    answer for all three: there is nothing to gain by saying which."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "That link cannot be used."
    default_code = VERIFICATION_FAILED


@method_decorator(csrf_protect, name="dispatch")
class PendingEmailView(APIView):
    """Start verifying an address, by sending a link to it."""

    permission_classes = (IsAuthenticated,)
    throttle_classes = (PendingEmailThrottle,)

    @extend_schema(
        request=PendingEmailSerializer,
        responses={
            202: OpenApiResponse(description="A message is on its way."),
            400: OpenApiResponse(description="The body was not accepted."),
            401: OpenApiResponse(description="Nobody is signed in."),
            429: OpenApiResponse(description="Too many attempts."),
            503: OpenApiResponse(description="This instance cannot send email."),
        },
        summary="Send a verification link to an address",
    )
    def post(self, request: Request) -> Response:
        """Record the address as pending and send the link that confirms it.

        `202` rather than `200`: what has happened is that a message was handed
        to a mail server, and whether it arrives is not something this response
        can honestly claim.
        """
        # First, and before the row is touched: with no provider there is no
        # link to send, and recording an address as pending would leave somebody
        # waiting for a message that was never going to arrive.
        if not email_available():
            raise EmailUnavailableError

        details = PendingEmailSerializer(data=request.data)
        details.is_valid(raise_exception=True)
        user = cast(User, request.user)

        if not user.check_password(details.validated_data["password"]):
            raise ValidationError(
                {"password": [ErrorDetail("That password is wrong.", WRONG_PASSWORD)]}
            )

        address = details.validated_data["email"]
        # Not the last word — the unique index is — but it turns the common case
        # into a message about a field instead of a failure at the far end of a
        # link somebody has already been sent.
        if User.objects.filter(email=address).exclude(pk=user.pk).exists():
            raise ValidationError(
                {"email": [ErrorDetail("That address is in use.", EMAIL_TAKEN)]}
            )

        user.pending_email = address
        user.save(update_fields=["pending_email"])

        try:
            send_verification(user, address)
        except EmailUnavailable as unavailable:
            raise EmailUnavailableError from unavailable

        return Response(status=status.HTTP_202_ACCEPTED)


@method_decorator(csrf_protect, name="dispatch")
class VerifyEmailView(APIView):
    """Finish it, from the link in the message."""

    authentication_classes = (SessionAuthentication,)
    permission_classes = (AllowAny,)
    throttle_classes = (VerifyEmailThrottle,)

    @extend_schema(
        request=VerifyEmailSerializer,
        responses={
            200: UserSerializer,
            400: OpenApiResponse(description="That link cannot be used."),
            429: OpenApiResponse(description="Too many attempts."),
        },
        summary="Confirm an address from the link that was sent to it",
    )
    def post(self, request: Request) -> Response:
        """Make the pending address the verified one.

        Open to anybody holding the token, signed in or not: somebody may well
        follow the link in a browser that has no session, and the token is what
        is being trusted rather than the session.
        """
        details = VerifyEmailSerializer(data=request.data)
        details.is_valid(raise_exception=True)

        try:
            user = confirm(details.validated_data["token"])
        except VerificationFailed as failed:
            raise VerificationFailedError from failed
        except IntegrityError as taken:
            # Somebody verified the same address first. The check when it was set
            # cannot rule this out, because the two can happen in either order.
            raise ValidationError(
                {"token": [ErrorDetail("That address is in use.", EMAIL_TAKEN)]}
            ) from taken

        return Response(UserSerializer(user).data)
