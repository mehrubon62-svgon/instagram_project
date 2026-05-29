import { useEffect, useRef, useState } from "react";

interface Args {
  onRefresh: () => Promise<void> | void;
  /** Distance after which refresh triggers */
  threshold?: number;
  /** Maximum indicator offset */
  maxPull?: number;
  /** Target container. Defaults to window */
  scrollEl?: HTMLElement | Window | null;
}

interface State {
  /** Current indicator offset in px (0 = hidden) */
  pull: number;
  /** Whether a refresh is in progress */
  refreshing: boolean;
  /** Whether release would trigger a refresh (visual hint) */
  ready: boolean;
}

const TOUCH_OPTS: AddEventListenerOptions = { passive: false };

/**
 * Pull-to-refresh gesture for mobile and desktop (with the left mouse button held).
 *
 * Only active when the container is already at the very top (scrollTop === 0).
 * Returns the state and a ref for the container, which must receive touch events.
 */
export function usePullToRefresh({
  onRefresh,
  threshold = 70,
  maxPull = 110,
}: Args) {
  const [pull, setPull] = useState(0);
  const [refreshing, setRefreshing] = useState(false);
  const [ready, setReady] = useState(false);

  const startYRef = useRef<number | null>(null);
  const pullingRef = useRef(false);
  const refreshingRef = useRef(false);

  useEffect(() => {
    refreshingRef.current = refreshing;
  }, [refreshing]);

  useEffect(() => {
    const target = window;

    function isAtTop(): boolean {
      const sy = window.scrollY || document.documentElement.scrollTop || 0;
      return sy <= 0;
    }

    function onTouchStart(e: TouchEvent) {
      if (refreshingRef.current) return;
      if (!isAtTop()) {
        startYRef.current = null;
        return;
      }
      startYRef.current = e.touches[0].clientY;
      pullingRef.current = true;
    }

    function onTouchMove(e: TouchEvent) {
      if (!pullingRef.current || startYRef.current == null) return;
      const dy = e.touches[0].clientY - startYRef.current;
      if (dy <= 0) {
        // User started scrolling upward — bail out
        pullingRef.current = false;
        setPull(0);
        setReady(false);
        return;
      }
      // Apply drag resistance while pulling
      const damped = Math.min(maxPull, dy * 0.6);
      setPull(damped);
      setReady(damped >= threshold);
      if (damped > 8) e.preventDefault();
    }

    async function onTouchEnd() {
      if (!pullingRef.current) return;
      pullingRef.current = false;
      const final = pull;
      startYRef.current = null;
      if (final >= threshold && !refreshingRef.current) {
        setRefreshing(true);
        try {
          await onRefresh();
        } finally {
          setRefreshing(false);
          setPull(0);
          setReady(false);
        }
      } else {
        setPull(0);
        setReady(false);
      }
    }

    target.addEventListener("touchstart", onTouchStart, TOUCH_OPTS);
    target.addEventListener("touchmove", onTouchMove, TOUCH_OPTS);
    target.addEventListener("touchend", onTouchEnd);
    target.addEventListener("touchcancel", onTouchEnd);

    return () => {
      target.removeEventListener("touchstart", onTouchStart);
      target.removeEventListener("touchmove", onTouchMove);
      target.removeEventListener("touchend", onTouchEnd);
      target.removeEventListener("touchcancel", onTouchEnd);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pull, threshold, maxPull]);

  return { pull, refreshing, ready } as State;
}
