import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import ProfileForm from "@/features/user/profile/ProfileForm";

const emptyProfile = {
  name: "",
  phone: "",
  location: "",
  bio: "",
  clinic_name: "",
  specialization: "",
  shelter_name: "",
  consultation_fee: "",
  experience_years: "",
};

const mapUserToProfile = (user) => ({
  name: user?.name || "",
  phone: user?.phone || "",
  location: user?.location || "",
  bio: user?.bio || "",
  clinic_name: user?.clinic_name || "",
  specialization: user?.specialization || "",
  shelter_name: user?.shelter_name || "",
  consultation_fee: user?.consultation_fee ?? "",
  experience_years: user?.experience_years ?? "",
});

const ProfilePage = ({ API }) => {
  const { user, refreshUser } = useAuth();
  const [profile, setProfile] = useState(emptyProfile);
  const [loading, setLoading] = useState(Boolean(user));

  useEffect(() => {
    if (!user) {
      setProfile(emptyProfile);
      setLoading(false);
      return;
    }

    const run = async () => {
      try {
        setLoading(true);
        const res = await axios.get(`${API}/auth/me`);
        setProfile(mapUserToProfile(res.data));
      } catch (error) {
        toast.error(error.response?.data?.detail || "Failed to load profile");
      } finally {
        setLoading(false);
      }
    };

    run();
  }, [API, user]);

  const onSave = async () => {
    if (!user) {
      toast.error("Please sign in to edit your profile");
      return;
    }

    try {
      const payload = {
        name: profile.name,
        phone: profile.phone,
        location: profile.location,
        bio: profile.bio,
        clinic_name: profile.clinic_name || undefined,
        specialization: profile.specialization || undefined,
        shelter_name: profile.shelter_name || undefined,
        consultation_fee: profile.consultation_fee === "" ? undefined : Number(profile.consultation_fee),
        experience_years: profile.experience_years === "" ? undefined : Number(profile.experience_years),
      };
      const res = await axios.put(`${API}/auth/profile`, payload);
      setProfile(mapUserToProfile(res.data.user));
      await refreshUser?.();
      toast.success("Profile saved");
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to save profile");
    }
  };

  if (loading) {
    return (
      <section className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
        <div className="h-72 animate-pulse rounded-2xl bg-slate-200" />
      </section>
    );
  }

  if (!user) {
    return (
      <section className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-slate-600">
          Please sign in to view and edit your profile.
        </div>
      </section>
    );
  }

  return (
    <section className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
      <ProfileForm
        profile={profile}
        setProfile={setProfile}
        onSave={onSave}
        email={user?.email}
        role={user?.role}
      />
    </section>
  );
};

export default ProfilePage;
