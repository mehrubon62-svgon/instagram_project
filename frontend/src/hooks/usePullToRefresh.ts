import { useEffect, useRef, useState } from "react";

interface Args {
  onRefresh: () => Promise<void> | void;
  /** Расстояние, после которого сработает refresh */
  threshold?: number;
  /** Максимальное смещение индикатора */
  maxPull?: number;
  /** Целевой контейнер. По умолчанию — window */
  scrollEl?: HTMLElement | Window | null;
}

interface State {
  /** Текущее смещение индикатора в px (0 — спрятан) */
  pull: number;
  /** Идёт ли загрузка */
  refreshing: boolean;
  /** Готов ли отпустить (visual подсказка) */
  ready: boolean;
}

const TOUCH_OPTS: AddEventListenerOptions = { passive: false };

/**
 * Pull-to-refresh жест для мобильных и desktop с зажатой левой кнопкой.
 *
 * Работает только когда контейнер уже на самом верху (scrollTop === 0).
 * Возвращает state и реф для контейнера, который должен иметь touch-events.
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
        // Пользователь начал скроллить вверх — выходим
        pullingRef.current = false;
        setPull(0);
        setReady(false);
        return;
      }
      // Тормозим при подтягивании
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
