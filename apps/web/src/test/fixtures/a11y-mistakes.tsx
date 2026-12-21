/**
 * Accessibility mistakes, made on purpose: each line below is one that
 * eslint-plugin-jsx-a11y exists to catch. src/test/eslint.test.ts lints this
 * file and requires every one of them to be reported, which is how an ESLint
 * the plugin has not declared support for is shown to still be linted (D62).
 *
 * Ignored by `pnpm run lint`, in eslint.config.js, and imported by nothing.
 */
export function A11yMistakes() {
  return (
    <div>
      <img src="/a-photo.png" />
      <div onClick={() => undefined}>open</div>
      <a href="#">more</a>
      <label>weight</label>
    </div>
  );
}
