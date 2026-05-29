import { ReactNode, useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

/**
 * Causes child pages to fade in smoothly on route change.
 */
export function RouteFade({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const [stamp, setStamp] = useState(pathname);

  useEffect(() => {
    setStamp(pathname);
  }, [pathname]);

  return (
    <div key={stamp} className="page-fade">
      {children}
    </div>
  );
}
