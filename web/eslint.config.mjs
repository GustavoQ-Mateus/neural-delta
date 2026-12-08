import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTypescript from "eslint-config-next/typescript";

const TEXT_ATTRIBUTE = "JSXAttribute[name.name=/^(alt|title|placeholder|aria-label|aria-description)$/]";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTypescript,
  {
    files: ["src/**/*.tsx"],
    rules: {
      "react/jsx-no-literals": ["error", { noStrings: true, ignoreProps: true }],
      "no-restricted-syntax": [
        "error",
        {
          selector: `${TEXT_ATTRIBUTE} > Literal, ${TEXT_ATTRIBUTE} > JSXExpressionContainer > Literal`,
          message: "Interface text comes from the translation files.",
        },
      ],
    },
  },
  globalIgnores([".next/**", "out/**", "build/**", "next-env.d.ts"]),
]);

export default eslintConfig;
