"use client";

import { clsx } from "clsx";
import type { RunStatus } from "@/lib/types";

interface BadgeProps {
  status: RunStatus | string;
  className?: string;
}

const STATUS_STYLES: Record<string, string> = {
  pending: "bg-yellow-100 text-yellow-800",
  running: "bg-blue-100 text-blue-800",
  completed: "bg-green-100 text-green-800",
  failed: "bg-red-100 text-red-800",
  cancelled: "bg-gray-100 text-gray-800",
};

export default function Badge({ status, className }: BadgeProps) {
  return (
    <span
      className={clsx(
        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium",
        STATUS_STYLES[status] ?? "bg-gray-100 text-gray-800",
        className
      )}
    >
      {status}
    </span>
  );
}
