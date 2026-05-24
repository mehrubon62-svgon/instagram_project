// Mirroring backend Pydantic schemas

export interface User {
  id: number;
  username: string;
  full_name: string | null;
  avatar_url: string | null;
  bio?: string | null;
  website?: string | null;
  is_private: boolean;
  is_verified: boolean;
}

export interface UserStats {
  posts_count: number;
  followers_count: number;
  following_count: number;
}

export interface UserProfile extends User {
  stats: UserStats;
  is_following: boolean;
  follow_status: "pending" | "accepted" | null;
}

export interface UserMe extends User {
  email: string;
  phone: string | null;
  gender: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface Media {
  id: number;
  url: string;
  type: "image" | "video";
  order: number;
  width: number | null;
  height: number | null;
}

export interface Post {
  id: number;
  author: User;
  caption: string | null;
  location: string | null;
  comments_disabled: boolean;
  hide_likes: boolean;
  is_archived: boolean;
  is_pinned: boolean;
  is_draft: boolean;
  is_repost: boolean;
  repost_of_id: number | null;
  created_at: string;
  media: Media[];
  hashtags: string[];
  likes_count: number;
  comments_count: number;
  saves_count: number;
  reposts_count: number;
  is_liked: boolean;
}

export interface PostList {
  items: Post[];
  total: number;
}

export interface Comment {
  id: number;
  text: string;
  parent_id: number | null;
  author: User;
  created_at: string;
  likes_count: number;
  replies_count: number;
  is_liked: boolean;
}

export type StoryAudience = "public" | "followers" | "close_friends";

export interface Story {
  id: number;
  user: User;
  media_url: string;
  type: "image" | "video";
  caption: string | null;
  audience: StoryAudience;
  created_at: string;
  expires_at: string;
  views_count: number;
  is_viewed: boolean;
}

export interface StoryGroup {
  user: User;
  stories: Story[];
  has_unviewed: boolean;
}

export type MessageContentType = "text" | "image" | "video" | "voice" | "file" | "post" | "reel";

export interface SharedPostPreview {
  id: number;
  author: User;
  caption: string | null;
  cover_url: string | null;
}

export interface SharedReelPreview {
  id: number;
  user: User;
  caption: string | null;
  video_url: string;
  cover_url: string | null;
}

export interface Message {
  id: number;
  chat_id: number;
  sender: User;
  content_type: MessageContentType;
  text: string | null;
  media_url: string | null;
  file_name: string | null;
  file_size: number | null;
  voice_duration: number | null;
  reply_to_id: number | null;
  is_read: boolean;
  is_deleted: boolean;
  created_at: string;
  shared_post?: SharedPostPreview | null;
  shared_reel?: SharedReelPreview | null;
}

export type ChatType = "direct" | "group";
export type ChatRole = "owner" | "admin" | "member";

export interface ChatParticipant {
  user: User;
  role: ChatRole;
  joined_at: string;
  is_muted: boolean;
}

export interface Chat {
  id: number;
  type: ChatType;
  name: string | null;
  avatar_url: string | null;
  owner_id: number | null;
  peer: User | null;
  participants: ChatParticipant[];
  participants_count: number;
  last_message: Message | null;
  unread_count: number;
  last_message_at: string;
}

export interface Notification {
  id: number;
  type: string;
  actor: User;
  target_id: number | null;
  target_type: string | null;
  is_read: boolean;
  created_at: string;
}

export interface NotificationList {
  items: Notification[];
  total: number;
  unread: number;
}

export interface Reel {
  id: number;
  user: User;
  video_url: string;
  cover_url: string | null;
  caption: string | null;
  duration: number | null;
  audio: Audio | null;
  views_count: number;
  likes_count: number;
  comments_count: number;
  is_liked: boolean;
  created_at: string;
}

export interface Audio {
  id: number;
  title: string;
  artist: string | null;
  url: string;
  duration: number | null;
}

export interface Hashtag {
  id: number;
  name: string;
  posts_count: number;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}
