import { Bell, CheckCheck } from "lucide-react";
import { Button } from "@/components/ui/button";

const kindStyles = {
  success: "border-emerald-200 bg-emerald-50 text-emerald-800",
  warning: "border-amber-200 bg-amber-50 text-amber-800",
  error: "border-red-200 bg-red-50 text-red-800",
  info: "border-slate-200 bg-white text-slate-700",
};

const NotificationCenter = ({ notifications, onMarkRead, onMarkAllRead }) => {
  const unread = notifications.filter((item) => !item.read).length;

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900">Notifications</h1>
          <p className="text-slate-600">{unread} unread updates</p>
        </div>
        <Button variant="outline" onClick={onMarkAllRead} className="rounded-xl">
          <CheckCheck className="mr-2 h-4 w-4" /> Mark all as read
        </Button>
      </div>

      {notifications.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-slate-600">
          <Bell className="mx-auto mb-3 h-6 w-6 text-slate-400" />
          You are all caught up. No notifications yet.
        </div>
      ) : (
        <div className="space-y-3">
          {notifications.map((item) => (
            <article
              key={item.id}
              className={`rounded-2xl border p-4 ${kindStyles[item.kind] || kindStyles.info} ${item.read ? "opacity-70" : ""}`}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide opacity-70">{item.title || "Notification"}</p>
                  <p className="mt-1 text-sm font-semibold">{item.message || item.title}</p>
                  <p className="mt-1 text-xs opacity-80">
                    {new Date(item.createdAt || item.created_at || Date.now()).toLocaleString()}
                  </p>
                </div>
                {!item.read ? (
                  <Button variant="outline" className="rounded-lg" onClick={() => onMarkRead(item.id)}>
                    Mark read
                  </Button>
                ) : (
                  <span className="text-xs font-semibold">Read</span>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
};

export default NotificationCenter;
