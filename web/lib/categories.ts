import { Settings, Shield, Wrench, Gamepad2, Info, Package, type LucideIcon } from "lucide-react";

export interface CategoryMeta {
  icon: LucideIcon;
  label: string;
}

export const CATEGORY_META: Record<string, CategoryMeta> = {
  admin: { icon: Settings, label: "Admin" },
  moderation: { icon: Shield, label: "Moderation" },
  utility: { icon: Wrench, label: "Utility" },
  valorant: { icon: Gamepad2, label: "Valorant" },
  information: { icon: Info, label: "Information" },
  system: { icon: Settings, label: "System" },
};

export const CATEGORY_ORDER = ["admin", "moderation", "utility", "valorant", "information"];

export function categoryMeta(cat: string): CategoryMeta {
  return CATEGORY_META[cat] || { icon: Package, label: cat.charAt(0).toUpperCase() + cat.slice(1) };
}
