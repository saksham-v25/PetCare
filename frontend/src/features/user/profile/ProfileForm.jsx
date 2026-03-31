import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

const ProfileForm = ({ profile, setProfile, onSave, email, role }) => {
  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
      <div>
        <h1 className="text-3xl font-extrabold text-slate-900">Profile Management</h1>
        <p className="text-slate-600">Keep your account details and role-specific contact information updated.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          value={profile.name}
          placeholder="Full name"
          onChange={(e) => setProfile((s) => ({ ...s, name: e.target.value }))}
        />
        <Input
          value={profile.phone}
          placeholder="Phone"
          onChange={(e) => setProfile((s) => ({ ...s, phone: e.target.value }))}
        />
        <Input value={email || ""} disabled placeholder="Email" />
        <Input value={role || ""} disabled placeholder="Role" />
        <Input
          value={profile.location}
          placeholder="Location"
          onChange={(e) => setProfile((s) => ({ ...s, location: e.target.value }))}
        />
        {role === "shelter" && (
          <Input
            value={profile.shelter_name}
            placeholder="Shelter name"
            onChange={(e) => setProfile((s) => ({ ...s, shelter_name: e.target.value }))}
          />
        )}
        {role === "vet" && (
          <Input
            value={profile.clinic_name}
            placeholder="Clinic name"
            onChange={(e) => setProfile((s) => ({ ...s, clinic_name: e.target.value }))}
          />
        )}
      </div>

      {role === "vet" && (
        <div className="grid gap-4 sm:grid-cols-3">
          <Input
            value={profile.specialization}
            placeholder="Specialization"
            onChange={(e) => setProfile((s) => ({ ...s, specialization: e.target.value }))}
          />
          <Input
            type="number"
            min="0"
            value={profile.experience_years}
            placeholder="Experience years"
            onChange={(e) => setProfile((s) => ({ ...s, experience_years: e.target.value }))}
          />
          <Input
            type="number"
            min="0"
            value={profile.consultation_fee}
            placeholder="Consultation fee"
            onChange={(e) => setProfile((s) => ({ ...s, consultation_fee: e.target.value }))}
          />
        </div>
      )}

      <Textarea
        value={profile.bio}
        placeholder="Short bio"
        onChange={(e) => setProfile((s) => ({ ...s, bio: e.target.value }))}
      />

      <Button className="rounded-xl bg-sky-600 text-white hover:bg-sky-700" onClick={onSave}>
        Save Profile
      </Button>
    </section>
  );
};

export default ProfileForm;
