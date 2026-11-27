import * as React from "react";
import { cn } from "@/lib/utils";
export function Button({ className, variant = "primary", ...props }: React.ButtonHTMLAttributes<HTMLButtonElement> & {variant?: "primary"|"secondary"|"ghost"}) { const styles = {primary:"bg-brand text-white hover:opacity-90",secondary:"bg-panel border hover:bg-ink/5",ghost:"hover:bg-ink/5"}; return <button className={cn("focus-ring inline-flex items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50", styles[variant], className)} {...props} />; }
