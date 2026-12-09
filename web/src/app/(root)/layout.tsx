import type { Metadata } from "next";
import type { ReactNode } from "react";
import english from "../../../messages/en.json";
import { routing } from "../../i18n/routing";
import "../globals.css";

export const metadata: Metadata = { title: english.Home.title };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang={routing.defaultLocale}>
      <body>{children}</body>
    </html>
  );
}
