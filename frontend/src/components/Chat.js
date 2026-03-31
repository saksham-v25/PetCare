import { useCallback, useEffect, useRef, useState } from "react";
import io from "socket.io-client";
import axios from "axios";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Send, Trash2 } from "lucide-react";

/**
 * Chat Component
 * Provides real-time messaging between users in a specific room.
 */
const Chat = ({ API, user, room, roomName }) => {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState("");
  const [typingUsers, setTypingUsers] = useState([]);
  const [isSocketConnected, setIsSocketConnected] = useState(false);
  const socketRef = useRef();
  const scrollRef = useRef();
  const typingTimeoutRef = useRef();
  const triedFallbackPathRef = useRef(false);
  const pollTimerRef = useRef(null);
  const userId = user.id || user.user_id;

  const fetchHistory = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/chat/history/${room}`, { params: { ts: Date.now() } });
      setMessages(res.data);
    } catch (error) {
      console.error("Failed to fetch chat history");
    }
  }, [API, room]);

  useEffect(() => {
    if (!room) return () => {};
    // Connect to Socket.io
    const socketUrl = API.replace("/api", "");
    triedFallbackPathRef.current = false;
    const initSocket = (pathValue) => {
      socketRef.current = io(socketUrl, {
        path: pathValue,
        transports: ["websocket", "polling"],
        reconnection: true,
        reconnectionAttempts: 10,
        timeout: 8000,
      });

      socketRef.current.on("connect", () => {
        setIsSocketConnected(true);
        socketRef.current.emit("join", { room });
      });

      socketRef.current.on("reconnect", () => {
        setIsSocketConnected(true);
        socketRef.current.emit("join", { room });
      });

      socketRef.current.on("connect_error", () => {
        setIsSocketConnected(false);
        if (triedFallbackPathRef.current) return;
        triedFallbackPathRef.current = true;
        socketRef.current.disconnect();
        initSocket("/socket.io");
      });

      socketRef.current.on("disconnect", () => {
        setIsSocketConnected(false);
      });
    };
    initSocket("/ws/socket.io");

    // Listen for messages
    socketRef.current.on("message", (msg) => {
      setMessages((prev) => [...prev, msg]);
    });

    socketRef.current.on("typing:start", (payload) => {
      if (!payload?.sender_id) return;
      setTypingUsers((prev) =>
        prev.some((u) => u.sender_id === payload.sender_id)
          ? prev
          : [...prev, payload]
      );
    });

    socketRef.current.on("typing:stop", (payload) => {
      if (!payload?.sender_id) return;
      setTypingUsers((prev) => prev.filter((u) => u.sender_id !== payload.sender_id));
    });

    // Fetch history
    fetchHistory();
    pollTimerRef.current = setInterval(fetchHistory, 1500);

    return () => {
      if (typingTimeoutRef.current) clearTimeout(typingTimeoutRef.current);
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
      socketRef.current?.disconnect();
      setIsSocketConnected(false);
    };
  }, [API, fetchHistory, room]);

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!inputText.trim() || !room) return;

    const outgoingText = inputText.trim();
    const msgData = {
      room,
      sender_id: userId,
      sender_name: user.name,
      text: outgoingText
    };
    setInputText("");

    if (socketRef.current?.connected) {
      socketRef.current.emit("message", msgData);
      socketRef.current.emit("typing:stop", {
        room,
        sender_id: userId,
      });
      return;
    }

    try {
      const res = await axios.post(`${API}/chat/messages`, {
        room,
        text: outgoingText,
        sender_name: user.name,
      });
      setMessages((prev) => [...prev, res.data]);
      fetchHistory();
    } catch (error) {
      setInputText(outgoingText);
      console.error("Failed to send chat message");
    }
  };

  const clearChat = async () => {
    if (!room) return;
    const confirmed = window.confirm("Clear all messages in this chat?");
    if (!confirmed) return;
    try {
      await axios.delete(`${API}/chat/history/${room}`);
      setMessages([]);
    } catch (error) {
      console.error("Failed to clear chat");
    }
  };

  const handleTyping = (value) => {
    setInputText(value);
    socketRef.current?.emit("typing:start", {
      room,
      sender_id: userId,
      sender_name: user.name,
    });
    if (typingTimeoutRef.current) clearTimeout(typingTimeoutRef.current);
    typingTimeoutRef.current = setTimeout(() => {
      socketRef.current?.emit("typing:stop", {
        room,
        sender_id: userId,
      });
    }, 900);
  };

  return (
    <Card className="flex flex-col h-[500px] app-card glass-card rounded-2xl shadow-sm">
      <CardHeader className="border-b bg-[#F8FAFC]/60">
        <div className="flex items-start justify-between gap-3">
          <div>
            <CardTitle className="text-lg font-semibold" style={{ fontFamily: "Poppins, sans-serif" }}>
              Chat with {roomName}
            </CardTitle>
            <p className={`mt-1 text-xs ${isSocketConnected ? "text-[#10B981]" : "text-[#F59E0B]"}`}>
              {isSocketConnected ? "Live connection" : "Sync mode (auto refresh)"}
            </p>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={clearChat}
            disabled={!room}
            className="rounded-lg border-[#F1D4D4] text-[#B91C1C] hover:bg-[#FEF2F2]"
          >
            <Trash2 className="mr-1 h-4 w-4" />
            Clear Chat
          </Button>
        </div>
      </CardHeader>
      <CardContent className="flex-1 overflow-y-auto p-4 space-y-4">
        {!room && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            Chat room is unavailable for this conversation.
          </div>
        )}
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex flex-col ${
              (msg.sender_id === userId) ? "items-end" : "items-start"
            }`}
          >
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-2 ${
                (msg.sender_id === userId)
                  ? "bg-[#10B981] text-white rounded-tr-none"
                  : "bg-[#EFF6FF] text-[#0F172A] rounded-tl-none"
              }`}
            >
              <p className="text-sm font-medium mb-1 opacity-70">{msg.sender_name}</p>
              <p className="text-sm leading-relaxed">{msg.text}</p>
            </div>
            <span className="text-[10px] text-[#7A7D8C] mt-1 px-1">
              {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </span>
          </div>
        ))}
        {typingUsers.length > 0 && (
          <p className="text-xs text-[#7A7D8C] italic">
            {typingUsers.map((u) => u.sender_name || "Someone").join(", ")} typing...
          </p>
        )}
        <div ref={scrollRef} />
      </CardContent>
      <form onSubmit={sendMessage} className="p-4 border-t bg-[#F8FAFC]/50 flex gap-2">
        <Input
          placeholder="Type your message..."
          value={inputText}
          onChange={(e) => handleTyping(e.target.value)}
          disabled={!room}
          className="flex-1 rounded-xl border-[#EAE8E3]"
        />
        <Button
          type="submit"
          size="icon"
          disabled={!room}
          className="bg-[#F59E0B] hover:bg-[#D97706] text-white rounded-xl h-10 w-10 flex-shrink-0"
        >
          <Send className="w-4 h-4" />
        </Button>
      </form>
    </Card>
  );
};

export default Chat;
