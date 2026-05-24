import { NavLink } from "react-router-dom";
import { Home, Search, PlusSquare, Film, User } from "lucide-react";

const tabs = [
  { to: "/feed", icon: Home, label: "Home" },
  { to: "/explore", icon: Search, label: "Explore" },
  { to: "/posts/create", icon: PlusSquare, label: "Create" },
  { to: "/reels", icon: Film, label: "Reels" },
  { to: "/profile/me", icon: User, label: "Profile" },
];

export function BottomNav() {
  return (
    <nav className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-app bg-bg/95 backdrop-blur border-t border-border z-50">
      <div className="flex">
        {tabs.map((t) => (
          <NavLink
            key={t.to}
            to={t.to}
            className={({ isActive }) =>
              `flex-1 flex flex-col items-center justify-center py-2.5 ${
                isActive ? "text-text" : "text-muted"
              }`
            }
            end={t.to === "/profile/me"}
          >
            <t.icon className="w-6 h-6" strokeWidth={1.8} />
          </NavLink>
        ))}
      </div>
    </nav>
  );
}
