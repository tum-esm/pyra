// @ts-check
import { defineConfig } from "astro/config";
import starlight from "@astrojs/starlight";
import mdx from "@astrojs/mdx";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  site: "https://tum-esm.github.io",
  base: "/pyra",
  integrations: [
    starlight({
      title: "PYRA 5",
      logo: { src: "./src/assets/pyra-5-snake-only.svg" },
      favicon: "/favicon.ico",
      social: [
        {
          icon: "github",
          label: "GitHub",
          href: "https://github.com/tum-esm/pyra",
        },
      ],
      editLink: {
        baseUrl: "https://github.com/tum-esm/pyra/edit/main/docs/",
      },
      sidebar: [
        { label: "Overview", link: "/" },
        {
          label: "User Guide",
          autogenerate: { directory: "user-guide" },
        },
        {
          label: "Developer Guide",
          autogenerate: { directory: "developer-guide" },
        },
        {
          label: "Contributor Guide",
          autogenerate: { directory: "contributor-guide" },
        },
      ],
      customCss: [
        "./src/styles/global.css",
        "@fontsource-variable/inter/wght.css",
        "@fontsource-variable/inter/wght-italic.css",
      ],
    }),
    mdx(),
  ],
  vite: { plugins: [tailwindcss()] },
});
