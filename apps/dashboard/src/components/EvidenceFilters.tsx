"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";

export function EvidenceFilters() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const createQueryString = useCallback(
    (name: string, value: string) => {
      const params = new URLSearchParams(searchParams.toString());
      if (value) {
        params.set(name, value);
      } else {
        params.delete(name);
      }
      return params.toString();
    },
    [searchParams]
  );

  return (
    <div className="flex flex-wrap gap-4 mb-6">
      <input
        type="text"
        placeholder="Filter by repo..."
        defaultValue={searchParams.get("repo") ?? ""}
        onChange={(e) => {
          router.push(`/dashboard?${createQueryString("repo", e.target.value)}`);
        }}
        className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-500 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
      />

      <select
        defaultValue={searchParams.get("decision") ?? ""}
        onChange={(e) => {
          router.push(
            `/dashboard?${createQueryString("decision", e.target.value)}`
          );
        }}
        className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
      >
        <option value="">All decisions</option>
        <option value="allow">Allow</option>
        <option value="deny">Deny</option>
      </select>

      <input
        type="date"
        defaultValue={searchParams.get("from") ?? ""}
        onChange={(e) => {
          router.push(`/dashboard?${createQueryString("from", e.target.value)}`);
        }}
        className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
      />

      <input
        type="date"
        defaultValue={searchParams.get("to") ?? ""}
        onChange={(e) => {
          router.push(`/dashboard?${createQueryString("to", e.target.value)}`);
        }}
        className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
      />
    </div>
  );
}
