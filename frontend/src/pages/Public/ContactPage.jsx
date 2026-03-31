import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

const ContactPage = () => {
  const [form, setForm] = useState({ name: "", email: "", message: "" });

  const submit = (e) => {
    e.preventDefault();
    toast.success("Thanks, we received your message.");
    setForm({ name: "", email: "", message: "" });
  };

  return (
    <section className="mx-auto w-full max-w-3xl px-4 py-14 sm:px-6">
      <h1 className="text-3xl font-extrabold text-slate-900">Contact Us</h1>
      <p className="mt-3 text-slate-600">Questions about adoption, vet care, or platform support? Send us a message.</p>
      <form onSubmit={submit} className="mt-8 space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
        <Input value={form.name} placeholder="Full name" onChange={(e) => setForm((s) => ({ ...s, name: e.target.value }))} required />
        <Input type="email" value={form.email} placeholder="Email" onChange={(e) => setForm((s) => ({ ...s, email: e.target.value }))} required />
        <Textarea value={form.message} placeholder="How can we help?" onChange={(e) => setForm((s) => ({ ...s, message: e.target.value }))} required />
        <Button className="rounded-xl bg-sky-600 text-white hover:bg-sky-700">Send Message</Button>
      </form>
    </section>
  );
};

export default ContactPage;

