import { Link } from "react-router-dom";
import type { Post } from "@/types";
import { getMediaUrl } from "@/utils/format";
import { Pin, Layers } from "lucide-react";

export function PostGrid({ posts }: { posts: Post[] }) {
  return (
    <div className="grid grid-cols-3 gap-1">
      {posts.map((p) => {
        const cover = p.media[0];
        return (
          <Link
            key={p.id}
            to={`/posts/${p.id}`}
            className="relative aspect-square bg-card overflow-hidden"
          >
            {cover && (
              <img
                src={getMediaUrl(cover.url)}
                alt=""
                className="w-full h-full object-cover"
              />
            )}
            {p.is_pinned && (
              <Pin className="absolute top-1 left-1 w-3.5 h-3.5 text-white drop-shadow" />
            )}
            {p.media.length > 1 && (
              <Layers className="absolute top-1 right-1 w-3.5 h-3.5 text-white drop-shadow" />
            )}
          </Link>
        );
      })}
    </div>
  );
}
