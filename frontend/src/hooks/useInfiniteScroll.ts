import { useCallback, useEffect, useRef, useState } from "react";

interface Args<T> {
  fetcher: (args: { skip: number; limit: number }) => Promise<T[]>;
  limit?: number;
  deps?: React.DependencyList;
}

export function useInfiniteScroll<T>({ fetcher, limit = 10, deps = [] }: Args<T>) {
  const [items, setItems] = useState<T[]>([]);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(false);
  const sentinelRef = useRef<HTMLDivElement | null>(null);
  const initialLoadDone = useRef(false);

  const loadInitial = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetcher({ skip: 0, limit });
      setItems(data);
      setHasMore(data.length >= limit);
      initialLoadDone.current = true;
    } finally {
      setLoading(false);
    }
  }, [fetcher, limit]);

  // initial load + reset on deps change
  useEffect(() => {
    initialLoadDone.current = false;
    setItems([]);
    setHasMore(true);
    loadInitial();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  const loadMore = useCallback(async () => {
    if (loading || !hasMore || !initialLoadDone.current) return;
    setLoading(true);
    try {
      const nextSkip = items.length;
      const data = await fetcher({ skip: nextSkip, limit });
      setItems((prev) => [...prev, ...data]);
      if (data.length < limit) setHasMore(false);
    } finally {
      setLoading(false);
    }
  }, [items.length, fetcher, limit, loading, hasMore]);

  const refresh = useCallback(async () => {
    await loadInitial();
  }, [loadInitial]);

  useEffect(() => {
    if (!sentinelRef.current) return;
    const obs = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) loadMore();
      },
      { rootMargin: "200px" }
    );
    obs.observe(sentinelRef.current);
    return () => obs.disconnect();
  }, [loadMore]);

  return { items, setItems, loading, hasMore, sentinelRef, refresh, loadMore };
}
