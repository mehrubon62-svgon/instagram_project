import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, Bell, BellOff, Smartphone } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Skeleton";
import {
  getCurrentSubscription,
  isPushSupported,
  subscribePush,
  unsubscribePush,
} from "@/utils/push";
import * as pushApi from "@/api/push";
import type { PushSubscriptionOut } from "@/api/push";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";
import { formatDate } from "@/utils/format";

export default function PushSettingsPage() {
  const nav = useNavigate();
  const supported = isPushSupported();
  const [subscribed, setSubscribed] = useState<boolean | null>(null);
  const [permission, setPermission] = useState<NotificationPermission | "unsupported">(
    supported ? Notification.permission : "unsupported"
  );
  const [list, setList] = useState<PushSubscriptionOut[] | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!supported) return;
    refresh();
  }, [supported]);

  async function refresh() {
    const cur = await getCurrentSubscription();
    setSubscribed(!!cur);
    setPermission(Notification.permission);
    pushApi.listMine().then(setList).catch(() => setList([]));
  }

  async function turnOn() {
    setLoading(true);
    try {
      await subscribePush();
      toast("Push notifications enabled", "success");
      await refresh();
    } catch (e) {
      toast((e as Error).message || apiErrorMessage(e), "error");
    } finally {
      setLoading(false);
    }
  }

  async function turnOff() {
    setLoading(true);
    try {
      await unsubscribePush();
      toast("Push notifications disabled", "success");
      await refresh();
    } catch (e) {
      toast((e as Error).message || apiErrorMessage(e), "error");
    } finally {
      setLoading(false);
    }
  }

  async function sendTest() {
    try {
      const r = await pushApi.testPush();
      if (r.sent === 0) toast("No active subscriptions", "info");
      else toast(`Test sent to ${r.sent} device${r.sent > 1 ? "s" : ""}`, "success");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  async function removeOne(endpoint: string) {
    try {
      await pushApi.unsubscribe(endpoint);
      // Если это текущее устройство — также вызовем browser-unsubscribe
      const cur = await getCurrentSubscription();
      if (cur?.endpoint === endpoint) await cur.unsubscribe();
      await refresh();
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Push Notifications</h1>
      </header>

      <div className="p-4 space-y-3">
        {!supported ? (
          <div className="bg-card border border-border rounded-lg p-4 text-sm">
            Your browser does not support web push notifications.
          </div>
        ) : (
          <>
            <div className="flex items-center gap-3 bg-card border border-border rounded-lg p-3">
              {subscribed ? (
                <Bell className="w-5 h-5 text-accent" />
              ) : (
                <BellOff className="w-5 h-5 text-muted" />
              )}
              <div className="flex-1">
                <div className="text-sm font-medium">
                  {subscribed ? "Notifications are on" : "Notifications are off"}
                </div>
                <div className="text-xs text-muted">
                  {permission === "denied"
                    ? "Browser blocked notifications. Allow them in site settings."
                    : "Get pushed when you're not on the site."}
                </div>
              </div>
              {subscribed ? (
                <Button size="sm" variant="secondary" onClick={turnOff} loading={loading}>
                  Turn off
                </Button>
              ) : (
                <Button size="sm" onClick={turnOn} loading={loading} disabled={permission === "denied"}>
                  Turn on
                </Button>
              )}
            </div>

            {subscribed && (
              <Button full variant="secondary" onClick={sendTest}>
                Send test push
              </Button>
            )}
          </>
        )}
      </div>

      <div className="px-3 pt-2 pb-1 text-xs uppercase text-muted">Devices</div>
      <div className="divide-y divide-border">
        {list === null && (
          <div className="p-3 space-y-2">
            {Array.from({ length: 2 }).map((_, i) => (
              <Skeleton key={i} className="h-12 w-full" />
            ))}
          </div>
        )}
        {list && list.length === 0 && (
          <div className="p-6 text-center text-muted text-sm">No registered devices</div>
        )}
        {list?.map((s) => (
          <div key={s.id} className="flex items-center gap-3 px-3 py-3">
            <Smartphone className="w-5 h-5 text-muted" />
            <div className="flex-1 min-w-0">
              <div className="text-sm truncate">{s.user_agent || "Unknown device"}</div>
              <div className="text-xs text-muted">Added {formatDate(s.created_at)}</div>
            </div>
            <button onClick={() => removeOne(s.endpoint)} className="text-xs text-danger">
              Remove
            </button>
          </div>
        ))}
      </div>
    </AppLayout>
  );
}
