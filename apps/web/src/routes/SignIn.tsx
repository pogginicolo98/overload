import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";
import { z } from "zod";

import { LanguageChoice } from "@/components/LanguageChoice";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { errorKeys, useSignIn } from "@/auth/session";

/**
 * The credentials form.
 *
 * react-hook-form with zod, which D46 reserves for the real forms — the set
 * grid gets inline inputs and no form manager. The field is named for what it
 * holds rather than for one of the two things it accepts, matching the API
 * (D20).
 */
const credentials = z.object({
  username_or_email: z.string().trim().min(1),
  password: z.string().min(1),
});

type Credentials = z.infer<typeof credentials>;

export function SignIn() {
  const { t } = useTranslation();
  const signIn = useSignIn();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<Credentials>({ resolver: zodResolver(credentials) });

  const onSubmit = (values: Credentials) => {
    signIn.mutate(values);
  };

  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-sm flex-col justify-center gap-6 p-4">
      <div className="flex items-baseline justify-between">
        <h1 className="text-2xl font-semibold">{t("signIn.title")}</h1>
        <LanguageChoice />
      </div>

      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => void handleSubmit(onSubmit)(event)}
        noValidate
      >
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="username_or_email">{t("signIn.usernameOrEmail")}</Label>
          <Input
            id="username_or_email"
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            aria-invalid={errors.username_or_email !== undefined}
            aria-describedby={
              errors.username_or_email ? "username_or_email-error" : undefined
            }
            {...register("username_or_email")}
          />
          {errors.username_or_email && (
            <p id="username_or_email-error" className="text-sm text-red-700">
              {t("signIn.usernameOrEmailRequired")}
            </p>
          )}
        </div>

        <div className="flex flex-col gap-1.5">
          <Label htmlFor="password">{t("signIn.password")}</Label>
          <Input
            id="password"
            type="password"
            autoComplete="current-password"
            aria-invalid={errors.password !== undefined}
            aria-describedby={errors.password ? "password-error" : undefined}
            {...register("password")}
          />
          {errors.password && (
            <p id="password-error" className="text-sm text-red-700">
              {t("signIn.passwordRequired")}
            </p>
          )}
        </div>

        {signIn.isError && (
          // role="alert" so that a screen reader announces a refusal that
          // appears without the focus moving anywhere.
          <p role="alert" className="text-sm text-red-700">
            {t(errorKeys(signIn.error))}
          </p>
        )}

        <Button type="submit" disabled={signIn.isPending}>
          {signIn.isPending ? t("signIn.submitting") : t("signIn.submit")}
        </Button>
      </form>
    </main>
  );
}
