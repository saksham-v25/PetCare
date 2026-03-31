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
                        {match.pet?.name} ({match.pet?.breed}) - {match.score}%
                      </p>
                      <p className="text-xs text-[#7A7D8C]">{(match.reasons || []).join(", ")}</p>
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
            <DialogTitle style={{ fontFamily: "Poppins, sans-serif" }}>Disease Prediction</DialogTitle>
          </DialogHeader>
          <div className="rounded-xl border border-[#DBE4EE] bg-[#F8FAFC] p-4">
            <p className="text-sm text-slate-700 whitespace-pre-wrap">{diseaseContent}</p>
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
