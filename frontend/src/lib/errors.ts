import { toast } from "sonner";

/**
 * Runs `action` and, if it fails, shows its error in a toast, unless an error toast already went up while it ran
 * (the caller's own, or its mutation's onError). The error is passed on either way.
 */
export async function withErrorToast<T>(action: () => T | Promise<T>): Promise<T> {
  const before = new Set(toast.getHistory().map((t) => t.id));
  try {
    return await action();
  } catch (e) {
    const shown = toast.getHistory().some((t) => !before.has(t.id) && "type" in t && t.type === "error");
    if (!shown) toast.error(e instanceof Error && e.message ? e.message : "That didn't work. Try again.");
    throw e;
  }
}
