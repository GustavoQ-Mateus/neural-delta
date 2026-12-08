"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { chooseLocale } from "../i18n/choose-locale";

export function LocaleRedirect() {
  const router = useRouter();

  useEffect(() => {
    router.replace(`/${chooseLocale(navigator.language)}/`);
  }, [router]);

  return null;
}
