import { ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { Bell, MessageCircle, RotateCcw } from "lucide-react";
import { BottomNav } from "./BottomNav";
import { useWS } from "@/store/wsStore";

interface Props {
  children: ReactNode;
  hideHeader?: boolean;
  hideBottomNav?: boolean;
  title?: string;
  /** Если задан — в шапке Home появится кнопка обновить */
  onRefresh?: () => void;
}

export function AppLayout({ children, hideHeader, hideBottomNav, title, onRefresh }: Props) {
  const unread = useWS((s) => s.unreadNotifications);
  const { pathname } = useLocation();
  const showHomeHeader = !hideHeader && pathname.startsWith("/feed");

  return (
    <div className="min-h-screen w-full max-w-app mx-auto bg-bg flex flex-col">
      {showHomeHeader && (
        <header className="sticky top-0 z-40 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3">
          <h1 className="text-lg font-bold tracking-tight">Insta</h1>
          <div className="ml-auto flex items-center gap-1">
            {onRefresh && (
              <button onClick={onRefresh} className="p-1.5" aria-label="Refresh">
                <RotateCcw className="w-5 h-5" strokeWidth={1.8} />
              </button>
            )}
            <Link to="/notifications" className="relative p-1.5">
              <Bell className="w-6 h-6" strokeWidth={1.8} />
              {unread > 0 && (
                <span className="absolute -top-0.5 -right-0.5 min-w-4 h-4 px-1 rounded-full bg-danger text-[10px] flex items-center justify-center">
                  {unread > 9 ? "9+" : unread}
                </span>
              )}
            </Link>
            <Link to="/chats" className="p-1.5">
              <MessageCircle className="w-6 h-6" strokeWidth={1.8} />
            </Link>
          </div>
        </header>
      )}
      {!hideHeader && !showHomeHeader && title && (
        <header className="sticky top-0 z-40 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3">
          <h1 className="text-base font-semibold">{title}</h1>
        </header>
      )}

      <main className={`flex-1 ${hideBottomNav ? "" : "pb-16"}`}>{children}</main>

      {!hideBottomNav && <BottomNav />}
    </div>
  );
}
