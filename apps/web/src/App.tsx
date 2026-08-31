import { useTranslation } from "react-i18next";

/** The shell. The screens arrive with the state they need. */
export function App() {
  const { t } = useTranslation();
  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-sm items-center p-4">
      <h1 className="text-2xl font-semibold">{t("app.name")}</h1>
    </main>
  );
}
