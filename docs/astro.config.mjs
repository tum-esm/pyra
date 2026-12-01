// @ts-check
import { defineConfig } from "astro/config";
import starlight from "@astrojs/starlight";
import mdx from "@astrojs/mdx";
import react from "@astrojs/react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  site: "https://pyra.esm.ei.tum.de",
  base: "/docs",
  integrations: [
    starlight({
      title: "PYRA 4",
      logo: { src: "./src/assets/pyra.svg" },
      favicon: "/favicon.ico",
      social: [
        { icon: "github", label: "GitHub", href: "https://github.com/tum-esm/pyra" },
      ],
      editLink: {
        baseUrl: "https://github.com/tum-esm/pyra/edit/main/docs/",
      },
      sidebar: [
        { label: "Index", link: "/" },
        { label: "Getting Started", items: ["intro/contact"] },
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
        "@fontsource-variable/source-sans-3/wght.css",
        "@fontsource-variable/source-sans-3/wght-italic.css",
      ],
    }),
    react(),
    mdx(),
  ],
  vite: { plugins: [tailwindcss()] },
});
