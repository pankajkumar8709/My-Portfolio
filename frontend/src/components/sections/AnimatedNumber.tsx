import { motion, useReducedMotion, useInView, useMotionValue, useSpring, useTransform } from 'framer-motion';
import { useEffect, useRef } from 'react';

export function AnimatedNumber({ value }: { value: number }): React.JSX.Element {
  const ref     = useRef<HTMLSpanElement>(null);
  const inView  = useInView(ref, { once: true, amount: 0.2 });
  const reduced = useReducedMotion();
  const mv      = useMotionValue(0);
  const spring  = useSpring(mv, { duration: 1400, bounce: 0 });
  const display = useTransform(spring, (v) => Math.round(v).toLocaleString());

  useEffect(() => { if (inView) mv.set(value); }, [inView, mv, value]);

  return (
    <span ref={ref}>
      {reduced ? value.toLocaleString() : <motion.span>{display}</motion.span>}
    </span>
  );
}
