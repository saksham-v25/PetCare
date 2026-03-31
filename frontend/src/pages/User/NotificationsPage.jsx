import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import NotificationCenter from "@/features/user/notifications/NotificationCenter";
import { useAuth } from "@/context/AuthContext";
import {
  getNotifications,
  markAllNotificationsRead,
  markNotificationRead,
  setNotifications as persistNotifications,
} from "@/lib/localState";

const NotificationsPage = ({ API }) => {
  const { user } = useAuth();
  const [notifications, setNotifications] = useState(getNotifications());
  const [loading, setLoading] = useState(Boolean(user));

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      if (!user) {
        setNotifications(getNotifications());
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        const res = await axios.get(`${API}/notifications/my`);
        if (cancelled) return;
        const docs = Array.isArray(res.data) ? res.data : [];
        setNotifications(
          docs.map((item) => ({
            ...item,
            message: item.message || item.title || "Notification",
            createdAt: item.created_at || item.createdAt,
          }))
        );
      } catch (error) {
        if (!cancelled) {
          setNotifications(getNotifications());
          toast.error(error.response?.data?.detail || "Failed to load notifications");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    load();
    return () => {
      cancelled = true;
    };
  }, [API, user]);

  const handleMarkRead = async (id) => {
    if (user) {
      try {
        await axios.put(`${API}/notifications/${id}/read`);
        setNotifications((prev) => prev.map((item) => (item.id === id ? { ...item, read: true } : item)));
        return;
      } catch (error) {
        toast.error(error.response?.data?.detail || "Failed to update notification");
      }
    }
    const next = markNotificationRead(id);
    setNotifications(next);
    persistNotifications(next);
  };

  const handleMarkAllRead = async () => {
    if (user) {
      try {
        await axios.put(`${API}/notifications/read-all`);
        setNotifications((prev) => prev.map((item) => ({ ...item, read: true })));
        return;
      } catch (error) {
        toast.error(error.response?.data?.detail || "Failed to update notifications");
      }
    }
    const next = markAllNotificationsRead();
    setNotifications(next);
    persistNotifications(next);
  };

  return (
    <section className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
      {loading ? (
        <div className="h-72 animate-pulse rounded-2xl bg-slate-200" />
      ) : (
        <NotificationCenter
          notifications={notifications}
          onMarkRead={handleMarkRead}
          onMarkAllRead={handleMarkAllRead}
        />
      )}
    </section>
  );
};

export default NotificationsPage;
