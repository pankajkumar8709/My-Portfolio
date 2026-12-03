import { Component, lazy, Suspense, useEffect, useState } from 'react';
import type { ErrorInfo, ReactNode } from 'react';
import { HeroFallback } from './HeroFallback';
import { useReducedMotionSafe } from '../../hooks/useReducedMotionSafe';

const Scene = lazy(() =>
  import('./HeroScene').then((m) => ({ default: m.HeroScene })),
);

class SceneBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError(): { failed: boolean } { return { failed: true }; }
  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('Hero scene failed to render', error, info.componentStack);
  }
  render(): ReactNode {
    return this.state.failed ? <HeroFallback /> : this.props.children;
  }
}

function supportsWebGL(): boolean {
  try {
    const c = document.createElement('canvas');
    return Boolean(c.getContext('webgl2') || c.getContext('webgl'));
  } catch { return false; }
}

export function HeroVisual(): React.JSX.Element {
  const reduced  = useReducedMotionSafe();
  const [desktop, setDesktop] = useState(false);
  const [webgl,   setWebgl]   = useState(false);

  useEffect(() => {
    const mq     = window.matchMedia('(min-width: 768px)');
    const update = (): void => setDesktop(mq.matches);
    update();
    mq.addEventListener('change', update);
    return () => mq.removeEventListener('change', update);
  }, []);

  useEffect(() => {
    if (desktop && !reduced) setWebgl(supportsWebGL());
  }, [desktop, reduced]);

  if (reduced || !desktop || !webgl) return <HeroFallback />;

  return (
    <SceneBoundary>
      <Suspense fallback={<HeroFallback />}>
        <Scene />
      </Suspense>
    </SceneBoundary>
  );
}
