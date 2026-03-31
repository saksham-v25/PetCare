import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";

const FAQPage = () => (
  <section className="mx-auto w-full max-w-4xl px-4 py-14 sm:px-6">
    <h1 className="text-3xl font-extrabold text-slate-900">Frequently Asked Questions</h1>
    <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-4">
      <Accordion type="single" collapsible>
        <AccordionItem value="adoption">
          <AccordionTrigger>How does adoption approval work?</AccordionTrigger>
          <AccordionContent>Shelters review requests, approve eligible adopters, and track handover and status updates.</AccordionContent>
        </AccordionItem>
        <AccordionItem value="health">
          <AccordionTrigger>Is AI health guidance a diagnosis?</AccordionTrigger>
          <AccordionContent>No. It is preliminary guidance only and should not replace licensed veterinary care.</AccordionContent>
        </AccordionItem>
        <AccordionItem value="fees">
          <AccordionTrigger>Are there platform fees?</AccordionTrigger>
          <AccordionContent>Adoption and service fees vary by role and selected plan inside the platform.</AccordionContent>
        </AccordionItem>
      </Accordion>
    </div>
  </section>
);

export default FAQPage;

