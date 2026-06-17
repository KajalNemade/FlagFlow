import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function envBadgeVariant(env: string) {
  if (env === "production") return "green" as const;
  if (env === "staging")    return "amber" as const;
  return "blue" as const;
}

export function actionBadgeVariant(action: string) {
  if (["created","enabled"].includes(action)) return "green" as const;
  if (["deleted","disabled","kill_switch_activated"].includes(action)) return "red" as const;
  return "blue" as const;
}
