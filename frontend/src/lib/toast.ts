/**
 * The toast store: one toast at a time, 5 s (the Undo window, D-036). Rendered by
 * components/Toast.tsx.
 */

export const TOAST_MS = 5_000;

export interface ToastMessage {
  id: number;
  text: string;
  undo?: () => void;
}

let toast: ToastMessage | null = null;
let nextId = 1;
let timer: ReturnType<typeof setTimeout> | undefined;
const listeners = new Set<() => void>();
const emit = () => listeners.forEach((listener) => listener());

/** Show a toast, replacing any current one. Returns its id. */
export function showToast(text: string, undo?: () => void): number {
  clearTimeout(timer);
  toast = { id: nextId++, text, undo };
  const id = toast.id;
  timer = setTimeout(() => dismissToast(id), TOAST_MS);
  emit();
  return id;
}

export function dismissToast(id?: number): void {
  if (toast && (id === undefined || toast.id === id)) {
    clearTimeout(timer);
    toast = null;
    emit();
  }
}

export function currentToast(): ToastMessage | null {
  return toast;
}

export function subscribeToast(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
