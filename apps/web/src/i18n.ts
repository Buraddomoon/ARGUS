import i18next from "i18next";
import { initReactI18next } from "react-i18next";
import ptBR from "./messages/pt-BR.json";
import en from "./messages/en.json";

export const languages = {
  "pt-BR": "Português (Brasil)",
  en: "English",
} as const;

export const i18n = i18next.createInstance();
export const i18nReady = i18n.use(initReactI18next).init({
  resources: { "pt-BR": { translation: ptBR }, en: { translation: en } },
  lng: "pt-BR",
  fallbackLng: "pt-BR",
  interpolation: { escapeValue: false },
});

declare module "i18next" {
  interface CustomTypeOptions {
    resources: { translation: typeof ptBR };
    strictKeyChecks: true;
  }
}
