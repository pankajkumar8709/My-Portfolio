/** True for uploaded PDFs, which cannot be shown in an <img> and open in a new tab instead. */
export const isPdf = (path: string): boolean => path.toLowerCase().endsWith('.pdf');
