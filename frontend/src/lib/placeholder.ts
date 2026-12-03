const MARKER = '[Placeholder]';

/** True for seed filler text that has not been replaced in the admin panel yet. */
export function isPlaceholder(value: string | null | undefined): boolean {
  return Boolean(value?.trim().startsWith(MARKER));
}

/** Returns the text, or null when it is empty or still a placeholder. */
export function realText(value: string | null | undefined): string | null {
  return value && !isPlaceholder(value) ? value : null;
}