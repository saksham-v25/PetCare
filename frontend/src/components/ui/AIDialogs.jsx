import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";

const AIDialogs = ({
  showAIDialog,
  setShowAIDialog,
  showDiseaseDialog,
  setShowDiseaseDialog,
  showTriageDialog,
  setShowTriageDialog,
  showSafeHomeDialog,
  setShowSafeHomeDialog,
  showPassportDialog,
  setShowPassportDialog,
  aiContent,
  diseaseContent,
  triageContent,
  safeHomeContent,
  passportData,
  aiMatches,
  recommendationForm,
}) => {
  const diseaseData = diseaseContent && typeof diseaseContent === "object" ? diseaseContent : null;
  const diseaseText = diseaseData?.prediction || diseaseData?.summary || (typeof diseaseContent === "string" ? diseaseContent : "");
  return (
    <>
      <Dialog open={showAIDialog} onOpenChange={setShowAIDialog}>
        <DialogContent className="bg-white rounded-2xl">
          <DialogHeader>
            <DialogTitle style={{ fontFamily: "Poppins, sans-serif" }}>AI Pet Recommendations</DialogTitle>
            <DialogDescription>Tell us your preferences</DialogDescription>
          </DialogHeader>
          {recommendationForm}
          {aiContent && (
            <div className="mt-4 p-4 bg-[#F4F1DE] rounded-xl">
              <p className="text-sm text-[#2B2D42] whitespace-pre-wrap">{aiContent}</p>
              {Array.isArray(aiMatches) && aiMatches.length > 0 && (
                <div className="mt-3 space-y-2">
                  {aiMatches.slice(0, 3).map((match) => (
                    <div key={match.pet?.id || match.pet?.name} className="rounded-lg bg-white p-2 border border-[#EAE8E3]">
                      <p className="text-sm font-semibold text-[#2B2D42]">
                        #{match.rank || 1} {match.pet?.name} ({match.pet?.breed}) - {match.score}%
                      </p>
                      <p className="text-xs text-[#7A7D8C]">{(match.reasons || []).join(", ")}</p>
                      {Array.isArray(match.compatibility_breakdown) && match.compatibility_breakdown.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1">
                          {match.compatibility_breakdown.slice(0, 3).map((item) => (
                            <span key={`${match.pet?.id || match.pet?.name}-${item.label}`} className="rounded-full bg-[#F4F1DE] px-2 py-1 text-[10px] font-semibold text-[#5C5470]">
                              {item.label} {item.score}%
                            </span>
                          ))}
                        </div>
                      )}
                      {Array.isArray(match.cautions) && match.cautions.length > 0 && (
                        <p className="mt-2 text-[11px] text-amber-700">
                          Watch-outs: {match.cautions[0]}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>

      <Dialog open={showDiseaseDialog} onOpenChange={setShowDiseaseDialog}>
        <DialogContent className="app-card glass-card rounded-2xl">
          <DialogHeader>
            <DialogTitle style={{ fontFamily: "Poppins, sans-serif" }}>Pet Health Assistant</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 rounded-xl border border-[#DBE4EE] bg-[#F8FAFC] p-4">
            <p className="text-xs font-semibold uppercase tracking-wide text-amber-700">
              General guidance only. Not a diagnosis.
            </p>
            <p className="text-sm text-slate-700 whitespace-pre-wrap">{diseaseText}</p>
            {diseaseData && (
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-slate-200 bg-white p-3">
                  <p className="text-xs font-semibold uppercase text-slate-500">Urgency</p>
                  <p className="mt-1 text-sm font-bold text-slate-900">
                    {diseaseData.urgency_level || "unknown"} {typeof diseaseData.urgency_score === "number" ? `(${diseaseData.urgency_score}/100)` : ""}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-3">
                  <p className="text-xs font-semibold uppercase text-slate-500">When to see vet</p>
                  <p className="mt-1 text-sm font-bold text-slate-900">{diseaseData.when_to_visit_vet || "If symptoms worsen or persist"}</p>
                </div>
              </div>
            )}
            {Array.isArray(diseaseData?.possible_concerns) && diseaseData.possible_concerns.length > 0 && (
              <div>
                <p className="text-sm font-semibold text-slate-900">Possible concerns</p>
                <ul className="mt-2 list-disc pl-5 text-sm text-slate-700">
                  {diseaseData.possible_concerns.slice(0, 4).map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
            )}
            {Array.isArray(diseaseData?.immediate_actions) && diseaseData.immediate_actions.length > 0 && (
              <div>
                <p className="text-sm font-semibold text-slate-900">Immediate actions</p>
                <ul className="mt-2 list-disc pl-5 text-sm text-slate-700">
                  {diseaseData.immediate_actions.slice(0, 4).map((item) => <li key={item}>{item}</li>)}
                </ul>
              </div>
            )}
            {diseaseData?.disclaimer && <p className="text-xs text-slate-500">{diseaseData.disclaimer}</p>}
          </div>
        </DialogContent>
      </Dialog>

      <Dialog open={showTriageDialog} onOpenChange={setShowTriageDialog}>
        <DialogContent className="bg-white rounded-2xl">
          <DialogHeader>
            <DialogTitle style={{ fontFamily: "Poppins, sans-serif" }}>Emergency Triage Result</DialogTitle>
          </DialogHeader>
          <div className="p-4 bg-[#F4F1DE] rounded-xl">
            <p className="text-sm text-[#2B2D42] whitespace-pre-wrap">{triageContent}</p>
          </div>
        </DialogContent>
      </Dialog>

      <Dialog open={showSafeHomeDialog} onOpenChange={setShowSafeHomeDialog}>
        <DialogContent className="bg-white rounded-2xl">
          <DialogHeader>
            <DialogTitle style={{ fontFamily: "Poppins, sans-serif" }}>Safe-Home Analysis</DialogTitle>
          </DialogHeader>
          <div className="p-4 bg-[#F4F1DE] rounded-xl">
            <p className="text-sm text-[#2B2D42] whitespace-pre-wrap">{safeHomeContent}</p>
          </div>
        </DialogContent>
      </Dialog>

      <Dialog open={showPassportDialog} onOpenChange={setShowPassportDialog}>
        <DialogContent className="bg-white rounded-2xl max-w-xl">
          <DialogHeader>
            <DialogTitle style={{ fontFamily: "Poppins, sans-serif" }}>Digital Pet Passport</DialogTitle>
          </DialogHeader>
          {passportData && (
            <div className="space-y-3">
              <p className="text-sm text-[#2B2D42]"><strong>ID:</strong> {passportData.passport_id}</p>
              <p className="text-sm text-[#2B2D42]"><strong>Pet:</strong> {passportData.pet?.name} ({passportData.pet?.breed})</p>
              <p className="text-sm text-[#2B2D42]"><strong>Shelter:</strong> {passportData.shelter?.name || "N/A"}</p>
              {passportData.qr_code_base64 ? (
                <img src={`data:image/png;base64,${passportData.qr_code_base64}`} alt="Passport QR" className="w-40 h-40 border border-[#EAE8E3] rounded-lg" />
              ) : (
                <p className="text-xs text-[#7A7D8C]">QR generation unavailable on server.</p>
              )}
              {passportData.handover_qr_code_base64 && (
                <div>
                  <p className="text-sm text-[#2B2D42] mb-1"><strong>Delivery Handover QR:</strong></p>
                  <img src={`data:image/png;base64,${passportData.handover_qr_code_base64}`} alt="Handover QR" className="w-40 h-40 border border-[#EAE8E3] rounded-lg" />
                </div>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </>
  );
};

export default AIDialogs;
