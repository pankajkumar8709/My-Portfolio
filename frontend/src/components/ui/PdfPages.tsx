import { useEffect, useRef, useState } from 'react';
import { GlobalWorkerOptions, getDocument } from 'pdfjs-dist';
import workerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url';

GlobalWorkerOptions.workerSrc = workerUrl;

const MAX_PAGES = 20;

/**
 * Renders every page of a PDF onto canvases that fill the container width.
 * Used instead of the browser's built-in viewer, which lays out differently in each browser.
 * Loaded lazily so PDF.js is only downloaded when a PDF is opened.
 */
export default function PdfPages({ src, title }: { src: string; title: string }): React.JSX.Element {
  const container = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');

  useEffect(() => {
    const root = container.current;
    if (!root) return undefined;
    let cancelled = false;
    const task = getDocument({ url: src });

    void (async () => {
      try {
        const pdf = await task.promise;
        const width = root.clientWidth;
        const ratio = window.devicePixelRatio || 1;
        for (let number = 1; number <= Math.min(pdf.numPages, MAX_PAGES); number += 1) {
          if (cancelled) return;
          const page = await pdf.getPage(number);
          const viewport = page.getViewport({ scale: (width / page.getViewport({ scale: 1 }).width) * ratio });
          const canvas = document.createElement('canvas');
          canvas.width = Math.floor(viewport.width);
          canvas.height = Math.floor(viewport.height);
          canvas.setAttribute('role', 'img');
          canvas.setAttribute('aria-label', `${title}, page ${number} of ${pdf.numPages}`);
          root.appendChild(canvas);
          await page.render({ canvas, viewport }).promise;
          if (number === 1 && !cancelled) setStatus('ready');
        }
      } catch {
        if (!cancelled) setStatus('error');
      }
    })();

    return () => {
      cancelled = true;
      void task.destroy();
      root.replaceChildren();
    };
  }, [src, title]);

  return (
    <>
      {status === 'loading' && <p className="media-note">loading pdf…</p>}
      {status === 'error' && (
        <p className="media-note">
          This PDF could not be shown here. <a href={src} target="_blank" rel="noopener noreferrer">Open it in a new tab</a>.
        </p>
      )}
      <div className="media-pdf" ref={container} />
    </>
  );
}
