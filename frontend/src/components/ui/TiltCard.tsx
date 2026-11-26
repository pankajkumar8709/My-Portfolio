import { useMotionValue, useReducedMotion, useSpring, useTransform, motion } from 'framer-motion';
import { useRef } from 'react';

export function TiltCard({
  children,
  className = '',
}: {
  children:  React.ReactNode;
  className?: string;
}): React.JSX.Element {
  const ref     = useRef<HTMLDivElement>(null);
  const pX      = useMotionValue(0);
  const pY      = useMotionValue(0);
  const reduced = useReducedMotion();

  const rotateX = useSpring(useTransform(pY, [-0.5, 0.5], [6, -6]),  { stiffness: 140, damping: 16 });
  const rotateY = useSpring(useTransform(pX, [-0.5, 0.5], [-6, 6]),  { stiffness: 140, damping: 16 });

  const onMove = (e: React.PointerEvent<HTMLDivElement>): void => {
    if (reduced || window.matchMedia('(hover: none)').matches || !ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    pX.set((e.clientX - rect.left) / rect.width  - 0.5);
    pY.set((e.clientY - rect.top)  / rect.height - 0.5);
  };

  const reset = (): void => { pX.set(0); pY.set(0); };

  return (
    <motion.div
      ref={ref}
      className={className}
      onPointerMove={onMove}
      onPointerLeave={reset}
      style={reduced ? undefined : { rotateX, rotateY, transformPerspective: 1000 }}
    >
      {children}
    </motion.div>
  );
}
