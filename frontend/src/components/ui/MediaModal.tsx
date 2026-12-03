import { AnimatePresence, motion } from 'framer-motion';
import { Download, Minimize2, X, ZoomIn } from 'lucide-react';
import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { isPdf } from '../../lib/media';

const PdfPages = lazy(() => import('./PdfPages'));

export interface MediaItem {
  src: string;
  title: string;
}

/**
 * Shows an uploaded image or PDF in a popup on top of the page.
 * Closes on Escape, a click outside the panel, or the close button, then returns focus to the trigger.
 * Content starts scaled to fit the screen (tall certificates included); zoom shows it at full panel width.
 */
export function MediaModal({ item, onClose }: { item: MediaItem | null; onClose: () => void }): React.JSX.Element {
  const closeButton = useRef<HTMLButtonElement>(null);
  const open = item !== null;
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;
  const [zoomed, setZoomed] = useState(false);
  const [canZoom, setCanZoom] = useState(false);
  const body = useRef<HTMLDivElement>(null);

  // Every newly opened item starts in fit-to-screen mode.
  useEffect(() => { setZoomed(false); setCanZoom(false); }, [item?.src]);

  // Zoom is only offered when fitting actually shrank the content (not on narrow phones, where
  // the width is already the limit). Images and PDF pages appear asynchronously, so watch for them.
  useEffect(() => {
    const root = body.current;
    if (!root || zoomed) return undefined;
    const media = (): Element[] => Array.from(root.querySelectorAll('img, canvas'));
    const measure = (): void => {
      const first = media()[0];
      if (!first) { setCanZoom(false); return; }
      // Natural width for images; canvases are already rendered at panel width or more.
      const natural = first instanceof HTMLImageElement ? first.naturalWidth : Number.POSITIVE_INFINITY;
      setCanZoom(first.getBoundingClientRect().width < Math.min(natural, root.clientWidth) - 4);
    };
    const resize = new ResizeObserver(measure);
    const watch = (): void => { media().forEach((element) => resize.observe(element)); measure(); };
    const mutations = new MutationObserver(watch);
    resize.observe(root);
    mutations.observe(root, { childList: true, subtree: true });
    watch();
    return () => { resize.disconnect(); mutations.disconnect(); };
  }, [item?.src, zoomed]);

  const toggleZoom = (): void => {
    if (!canZoom && !zoomed) return;
    setZoomed((value) => !value);
    body.current?.scrollTo({ top: 0 });
  };

  useEffect(() => {
    if (!open) return undefined;
    const trigger = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    closeButton.current?.focus();
    const onKey = (event: KeyboardEvent): void => { if (event.key === 'Escape') onCloseRef.current(); };
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
      document.body.style.overflow = previousOverflow;
      trigger?.focus();
    };
  }, [open]);

  return createPortal(
    <AnimatePresence>
      {item && (
        <motion.div
          className="media-modal"
          role="dialog"
          aria-modal="true"
          aria-label={item.title}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
        >
          <div className="media-panel" onClick={(event) => event.stopPropagation()}>
            <header className="media-bar">
              <span className="media-title">{item.title}</span>
              {(canZoom || zoomed) && (
                <button type="button" className="media-action" onClick={toggleZoom} aria-pressed={zoomed}>
                  {zoomed
                    ? <><Minimize2 size={14} aria-hidden="true" /> fit</>
                    : <><ZoomIn size={14} aria-hidden="true" /> zoom</>}
                </button>
              )}
              <a className="media-action" href={item.src} download aria-label={`Download ${item.title}`}>
                <Download size={14} aria-hidden="true" /> download
              </a>
              <button ref={closeButton} type="button" className="media-action" onClick={onClose} aria-label="Close">
                <X size={14} aria-hidden="true" />
              </button>
            </header>
            <div ref={body} className={`media-body ${zoomed ? 'is-zoomed' : 'is-fit'}${canZoom ? ' can-zoom' : ''}`}>
              {isPdf(item.src)
                ? <Suspense fallback={<p className="media-note">loading pdf…</p>}><PdfPages src={item.src} title={item.title} /></Suspense>
                : <img src={item.src} alt={item.title} onClick={toggleZoom} />}
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>,
    document.body,
  );
}
