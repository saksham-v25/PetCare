const safeParse = (raw, fallback) => {
  try {
    return JSON.parse(raw);
  } catch {
    return fallback;
  }
};

export const getFavorites = () => safeParse(localStorage.getItem("petcare_favorites") || "[]", []);
export const setFavorites = (favorites) => localStorage.setItem("petcare_favorites", JSON.stringify(favorites));

export const getNotifications = () => safeParse(localStorage.getItem("petcare_notifications") || "[]", []);
export const setNotifications = (notifications) => localStorage.setItem("petcare_notifications", JSON.stringify(notifications));

export const addNotification = (message, kind = "info") => {
  const existing = getNotifications();
  const next = [
    {
      id: `${Date.now()}_${Math.random().toString(16).slice(2, 8)}`,
      message,
      kind,
      read: false,
      createdAt: new Date().toISOString(),
    },
    ...existing,
  ].slice(0, 100);
  setNotifications(next);
  return next;
};

export const markNotificationRead = (id) => {
  const next = getNotifications().map((item) => (item.id === id ? { ...item, read: true } : item));
  setNotifications(next);
  return next;
};

export const markAllNotificationsRead = () => {
  const next = getNotifications().map((item) => ({ ...item, read: true }));
  setNotifications(next);
  return next;
};

const profileDefaults = {
  full_name: "",
  phone: "",
  city: "Mumbai",
  address: "",
  bio: "",
  preferred_pet_type: "Any",
};

export const getProfile = () => ({ ...profileDefaults, ...safeParse(localStorage.getItem("petcare_profile") || "{}", {}) });

export const setProfile = (profile) => {
  const payload = { ...profileDefaults, ...profile };
  localStorage.setItem("petcare_profile", JSON.stringify(payload));
  return payload;
};
