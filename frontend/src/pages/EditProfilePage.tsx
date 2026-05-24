import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, Camera } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Avatar } from "@/components/ui/Avatar";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Modal } from "@/components/ui/Modal";
import { useAuth } from "@/store/authStore";
import { changePassword, updateMe } from "@/api/auth";
import { uploadFile } from "@/api/media";
import { apiErrorMessage } from "@/api/client";
import { toast } from "@/store/toastStore";

export default function EditProfilePage() {
  const me = useAuth((s) => s.me);
  const hydrate = useAuth((s) => s.hydrate);
  const signOut = useAuth((s) => s.signOut);
  const nav = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    bio: "",
    website: "",
    phone: "",
    is_private: false,
  });
  const [avatar, setAvatar] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [pwOpen, setPwOpen] = useState(false);
  const [pwOld, setPwOld] = useState("");
  const [pwNew, setPwNew] = useState("");
  const [pwLoading, setPwLoading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (me) {
      setForm({
        full_name: me.full_name || "",
        bio: me.bio || "",
        website: me.website || "",
        phone: me.phone || "",
        is_private: me.is_private,
      });
      setAvatar(me.avatar_url);
    }
  }, [me]);

  async function onAvatarSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    e.target.value = "";
    try {
      const r = await uploadFile(f);
      setAvatar(r.url);
      await updateMe({ avatar_url: r.url });
      await hydrate();
      toast("Avatar updated", "success");
    } catch (err) {
      toast(apiErrorMessage(err), "error");
    }
  }

  async function save() {
    setLoading(true);
    try {
      await updateMe(form);
      await hydrate();
      toast("Profile updated", "success");
      nav(-1);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setLoading(false);
    }
  }

  async function submitPassword() {
    if (!pwOld || !pwNew) return;
    setPwLoading(true);
    try {
      await changePassword(pwOld, pwNew);
      toast("Password changed. Please sign in again.", "success");
      signOut();
      nav("/login");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setPwLoading(false);
    }
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Edit Profile</h1>
      </header>

      <div className="p-4 flex flex-col items-center">
        <button onClick={() => fileRef.current?.click()} className="relative">
          <Avatar src={avatar} name={me?.username} size="xl" />
          <div className="absolute bottom-0 right-0 bg-accent rounded-full p-1.5 ring-2 ring-bg">
            <Camera className="w-3.5 h-3.5 text-white" />
          </div>
        </button>
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={onAvatarSelect}
        />
        <div className="mt-2 text-sm text-muted">{me?.username}</div>
      </div>

      <div className="p-3 space-y-3">
        <Input
          label="Full name"
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
        />
        <Input
          label="Bio"
          value={form.bio}
          onChange={(e) => setForm({ ...form, bio: e.target.value })}
        />
        <Input
          label="Website"
          value={form.website}
          onChange={(e) => setForm({ ...form, website: e.target.value })}
        />
        <Input
          label="Phone"
          value={form.phone}
          onChange={(e) => setForm({ ...form, phone: e.target.value })}
        />

        <label className="flex items-center justify-between bg-card border border-border rounded-lg px-3 py-2.5">
          <div>
            <div className="text-sm font-medium">Private Account</div>
            <div className="text-xs text-muted">Only approved followers can see your posts.</div>
          </div>
          <input
            type="checkbox"
            checked={form.is_private}
            onChange={(e) => setForm({ ...form, is_private: e.target.checked })}
            className="w-5 h-5 accent-accent"
          />
        </label>

        <Button full size="lg" onClick={save} loading={loading}>
          Save
        </Button>
        <Button full variant="secondary" onClick={() => setPwOpen(true)}>
          Change password
        </Button>
        <Button full variant="danger" onClick={() => { signOut(); nav("/login"); }}>
          Log out
        </Button>
      </div>

      <Modal open={pwOpen} onClose={() => setPwOpen(false)} title="Change password">
        <div className="p-4 space-y-3">
          <Input
            placeholder="Current password"
            type="password"
            value={pwOld}
            onChange={(e) => setPwOld(e.target.value)}
          />
          <Input
            placeholder="New password"
            type="password"
            value={pwNew}
            onChange={(e) => setPwNew(e.target.value)}
          />
          <Button
            full
            size="lg"
            loading={pwLoading}
            disabled={!pwOld || pwNew.length < 6}
            onClick={submitPassword}
          >
            Update password
          </Button>
        </div>
      </Modal>
    </AppLayout>
  );
}
