import { Link } from "react-router-dom";
import type { User } from "@/types";
import { Avatar } from "@/components/ui/Avatar";

interface Props {
  user: User;
  right?: React.ReactNode;
}

export function UserRow({ user, right }: Props) {
  return (
    <div className="flex items-center gap-3 px-3 py-2">
      <Link to={`/profile/${user.id}`}>
        <Avatar src={user.avatar_url} name={user.username} size="md" />
      </Link>
      <Link to={`/profile/${user.id}`} className="flex-1 min-w-0">
        <div className="flex items-center gap-1 truncate">
          <span className="text-sm font-semibold truncate">{user.username}</span>
          {user.is_verified && <span className="text-accent text-xs">✓</span>}
        </div>
        {user.full_name && (
          <div className="text-xs text-muted truncate">{user.full_name}</div>
        )}
      </Link>
      {right}
    </div>
  );
}
