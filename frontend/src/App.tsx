import { useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Toaster } from "@/components/ui/Toaster";
import { PrivateRoute } from "@/components/shared/PrivateRoute";
import { RouteFade } from "@/components/shared/RouteFade";
import { useAuth } from "@/store/authStore";
import { useWS } from "@/store/wsStore";
import { ensureServiceWorker, isPushSupported } from "@/utils/push";

import LoginPage from "@/pages/LoginPage";
import RegisterPage from "@/pages/RegisterPage";
import FeedPage from "@/pages/FeedPage";
import ExplorePage from "@/pages/ExplorePage";
import CreatePostPage from "@/pages/CreatePostPage";
import ReelsPage from "@/pages/ReelsPage";
import ProfilePage from "@/pages/ProfilePage";
import EditProfilePage from "@/pages/EditProfilePage";
import PostPage from "@/pages/PostPage";
import ChatsPage from "@/pages/ChatsPage";
import ChatPage from "@/pages/ChatPage";
import CreateGroupPage from "@/pages/CreateGroupPage";
import GroupSettingsPage from "@/pages/GroupSettingsPage";
import NotificationsPage from "@/pages/NotificationsPage";
import HashtagPage from "@/pages/HashtagPage";
import FollowsListPage from "@/pages/FollowsListPage";
import StoryViewerPage from "@/pages/StoryViewerPage";
import CreateStoryPage from "@/pages/CreateStoryPage";
import SavedPage from "@/pages/SavedPage";
import DraftsPage from "@/pages/DraftsPage";
import MemoriesPage from "@/pages/MemoriesPage";
import ArchivePage from "@/pages/ArchivePage";
import RequestsPage from "@/pages/RequestsPage";
import CloseFriendsPage from "@/pages/CloseFriendsPage";
import SuggestedPage from "@/pages/SuggestedPage";
import PushSettingsPage from "@/pages/PushSettingsPage";
import EditPostPage from "@/pages/EditPostPage";
import CreateReelPage from "@/pages/CreateReelPage";

export default function App() {
  const hydrate = useAuth((s) => s.hydrate);
  const hasToken = useAuth((s) => s.hasToken);
  const wsConnect = useWS((s) => s.connect);
  const wsDisconnect = useWS((s) => s.disconnect);

  useEffect(() => {
    hydrate();
    if (isPushSupported()) {
      ensureServiceWorker().catch(() => {
        // dev mode may not provide a registered scope — not critical
      });
    }
  }, [hydrate]);

  useEffect(() => {
    if (hasToken) wsConnect();
    else wsDisconnect();
  }, [hasToken, wsConnect, wsDisconnect]);

  return (
    <BrowserRouter>
      <Toaster />
      <RouteFade>
        <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        <Route path="/" element={<Navigate to="/feed" replace />} />

        <Route path="/feed" element={<PrivateRoute><FeedPage /></PrivateRoute>} />
        <Route path="/explore" element={<PrivateRoute><ExplorePage /></PrivateRoute>} />
        <Route path="/suggested" element={<PrivateRoute><SuggestedPage /></PrivateRoute>} />

        <Route path="/posts/create" element={<PrivateRoute><CreatePostPage /></PrivateRoute>} />
        <Route path="/posts/:postId/edit" element={<PrivateRoute><EditPostPage /></PrivateRoute>} />
        <Route path="/posts/:postId" element={<PrivateRoute><PostPage /></PrivateRoute>} />

        <Route path="/reels" element={<PrivateRoute><ReelsPage /></PrivateRoute>} />
        <Route path="/reels/create" element={<PrivateRoute><CreateReelPage /></PrivateRoute>} />

        <Route path="/profile/:userId" element={<PrivateRoute><ProfilePage /></PrivateRoute>} />
        <Route path="/profile/me/edit" element={<PrivateRoute><EditProfilePage /></PrivateRoute>} />

        <Route path="/users/:userId/followers" element={<PrivateRoute><FollowsListPage type="followers" /></PrivateRoute>} />
        <Route path="/users/:userId/following" element={<PrivateRoute><FollowsListPage type="following" /></PrivateRoute>} />

        <Route path="/chats" element={<PrivateRoute><ChatsPage /></PrivateRoute>} />
        <Route path="/chats/new-group" element={<PrivateRoute><CreateGroupPage /></PrivateRoute>} />
        <Route path="/chats/:chatId/settings" element={<PrivateRoute><GroupSettingsPage /></PrivateRoute>} />
        <Route path="/chats/:chatId" element={<PrivateRoute><ChatPage /></PrivateRoute>} />

        <Route path="/notifications" element={<PrivateRoute><NotificationsPage /></PrivateRoute>} />
        <Route path="/hashtags/:name" element={<PrivateRoute><HashtagPage /></PrivateRoute>} />

        <Route path="/stories/create" element={<PrivateRoute><CreateStoryPage /></PrivateRoute>} />
        <Route path="/stories/:userId" element={<PrivateRoute><StoryViewerPage /></PrivateRoute>} />

        <Route path="/saved" element={<PrivateRoute><SavedPage /></PrivateRoute>} />
        <Route path="/drafts" element={<PrivateRoute><DraftsPage /></PrivateRoute>} />
        <Route path="/memories" element={<PrivateRoute><MemoriesPage /></PrivateRoute>} />
        <Route path="/archive" element={<PrivateRoute><ArchivePage /></PrivateRoute>} />
        <Route path="/requests" element={<PrivateRoute><RequestsPage /></PrivateRoute>} />
        <Route path="/close-friends" element={<PrivateRoute><CloseFriendsPage /></PrivateRoute>} />
        <Route path="/settings/push" element={<PrivateRoute><PushSettingsPage /></PrivateRoute>} />

        <Route path="*" element={<Navigate to="/feed" replace />} />
      </Routes>
      </RouteFade>
    </BrowserRouter>
  );
}
