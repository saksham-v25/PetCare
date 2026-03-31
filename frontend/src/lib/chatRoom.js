export const buildChatRoomId = (partyA, partyB) => {
  const first = String(partyA || "").trim();
  const second = String(partyB || "").trim();
  if (!first || !second) return "";
  const [a, b] = [first, second].sort((x, y) => x.localeCompare(y));
  return `chat_${a}_${b}`;
};

