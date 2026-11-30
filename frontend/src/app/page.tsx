
"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

const API =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

type Guruji = {
  id: number;
  guruji_name: string;
};

type Service = {
  id: number;
  service_name?: string;
  name?: string;
  description?: string;
  duration_minutes?: number;
  duration?: number;
};

type WorkingHour = {
  id?: number;
  day_of_week?: string;
  day?: string;
  opening_time?: string;
  closing_time?: string;
  is_available?: boolean;
};

type ChatMessage = {
  role: "assistant" | "user";
  content: string;
};

type ChatSession = Record<string, unknown>;

const initialMessage: ChatMessage = {
  role: "assistant",
  content:
    "Namaste! Welcome to Sastri Guruji. 🙏 I am your AI assistant. You can ask astrology-related questions or book an appointment with a Guruji. How can I help you today?",
};

const defaultHours = [
  { day: "Monday", time: "09:00 – 18:00" },
  { day: "Tuesday", time: "09:00 – 18:00" },
  { day: "Wednesday", time: "09:00 – 18:00" },
  { day: "Thursday", time: "09:00 – 18:00" },
  { day: "Friday", time: "09:00 – 18:00" },
  { day: "Saturday", time: "10:00 – 16:00" },
  { day: "Sunday", time: "Closed" },
];

function formatTime(value?: string) {
  if (!value) return "";
  return value.slice(0, 5);
}

export default function Home() {
  const [gurujis, setGurujis] = useState<Guruji[]>([]);
  const [services, setServices] = useState<Service[]>([]);
  const [workingHours, setWorkingHours] = useState<WorkingHour[]>([]);

  const [dataLoading, setDataLoading] = useState(true);
  const [dataError, setDataError] = useState("");

  const [chatMessages, setChatMessages] =
    useState<ChatMessage[]>([initialMessage]);
  const [chatInput, setChatInput] = useState("");
  const [chatSession, setChatSession] = useState<ChatSession>({});
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");

  const [selectedGurujiId, setSelectedGurujiId] = useState<number | null>(
    null
  );

  const chatEndRef = useRef<HTMLDivElement>(null);
  const chatInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    async function loadPageData() {
      setDataLoading(true);
      setDataError("");

      try {
        const [gurujiResponse, serviceResponse, hoursResponse] =
          await Promise.all([
            fetch(`${API}/api/v1/gurujis`),
            fetch(`${API}/api/v1/services`),
            fetch(`${API}/api/v1/working-hours`),
          ]);

        if (
          !gurujiResponse.ok ||
          !serviceResponse.ok ||
          !hoursResponse.ok
        ) {
          throw new Error("Unable to load information from the server.");
        }

        const gurujiData = await gurujiResponse.json();
        const serviceData = await serviceResponse.json();
        const hoursData = await hoursResponse.json();

        setGurujis(Array.isArray(gurujiData) ? gurujiData : []);
        setServices(Array.isArray(serviceData) ? serviceData : []);
        setWorkingHours(Array.isArray(hoursData) ? hoursData : []);
      } catch (error) {
        console.error("Page data loading error:", error);
        setDataError(
          "Unable to load information from the server. Make sure your backend server is running."
        );
      } finally {
        setDataLoading(false);
      }
    }

    loadPageData();
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages, chatLoading]);

  async function sendMessage(message: string) {
    const cleanMessage = message.trim();

    if (!cleanMessage || chatLoading) return;

    setChatError("");

    setChatMessages((previous) => [
      ...previous,
      { role: "user", content: cleanMessage },
    ]);

    setChatInput("");
    setChatLoading(true);

    try {
      const response = await fetch(
        `${API}/api/v1/booking-agent/chat`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({
            message: cleanMessage,
            session: chatSession,
          }),
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail ||
            result.message ||
            "The server could not process your message."
        );
      }

      if (result.session) {
        setChatSession(result.session);
      }

      setChatMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            result.reply || "Sorry, I could not generate a response.",
        },
      ]);
    } catch (error) {
      console.error("AI chat error:", error);

      setChatError(
        error instanceof Error
          ? error.message
          : "Unable to connect to the AI assistant."
      );
    } finally {
      setChatLoading(false);
      setTimeout(() => chatInputRef.current?.focus(), 100);
    }
  }

  function handleChatSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void sendMessage(chatInput);
  }

  function startNewChat() {
    setChatMessages([initialMessage]);
    setChatSession({});
    setChatInput("");
    setChatError("");
    setSelectedGurujiId(null);
    chatInputRef.current?.focus();
  }

  function focusChatInput() {
    document.getElementById("ai-chat")?.scrollIntoView({
      behavior: "smooth",
    });

    setTimeout(() => {
      chatInputRef.current?.focus();
    }, 350);
  }

  function openChatWithMessage(message: string) {
    document.getElementById("ai-chat")?.scrollIntoView({
      behavior: "smooth",
    });

    setTimeout(() => {
      void sendMessage(message);
    }, 350);
  }

  function selectGuruji(guruji: Guruji) {
    setSelectedGurujiId(guruji.id);

    openChatWithMessage(
      `I want to consult ${guruji.guruji_name}`
    );
  }

  const displayHours =
    workingHours.length > 0
      ? workingHours.map((item) => {
          const day = item.day_of_week || item.day || "";
          const available = item.is_available !== false;

          return {
            day,
            time: available
              ? `${formatTime(item.opening_time)} – ${formatTime(
                  item.closing_time
                )}`
              : "Closed",
          };
        })
      : defaultHours;

  return (
    <main className="min-h-screen bg-[#faf8f2] text-[#29251d]">

      {/* NAVIGATION */}
      <header className="sticky top-0 z-50 border-b border-[#e9dfc9] bg-[#faf8f2]/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">
          <a href="#home" className="flex items-center gap-3">
            <span className="text-3xl text-[#b28a43]">ॐ</span>
            <span>
              <span className="block text-lg font-bold tracking-[0.15em]">
                SASTRI GURUJI
              </span>
              <span className="block text-[10px] tracking-[0.2em] text-[#92784c]">
                VEDIC ASTROLOGY &amp; GUIDANCE
              </span>
            </span>
          </a>

          <nav className="hidden items-center gap-7 text-sm md:flex">
            <a href="#home" className="hover:text-[#a17b37]">Home</a>
            <a href="#gurujis" className="hover:text-[#a17b37]">Our Gurujis</a>
            <a href="#services" className="hover:text-[#a17b37]">Services</a>
            <a href="#hours" className="hover:text-[#a17b37]">Timings</a>
            <a
              href="#ai-chat"
              className="rounded-full bg-[#9c793b] px-5 py-2.5 text-white hover:bg-[#80602d]"
            >
              AI Assistant ↗
            </a>
          </nav>

          <a
            href="#ai-chat"
            className="rounded-full bg-[#9c793b] px-4 py-2 text-sm text-white md:hidden"
          >
            Talk to AI
          </a>
        </div>
      </header>

      {/* HERO */}
      <section
        id="home"
        className="relative overflow-hidden border-b border-[#eee4d1]"
      >
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-6 py-20 md:grid-cols-2 md:py-28">
          <div>
            <p className="mb-5 text-xs font-semibold tracking-[0.3em] text-[#a27d3e]">
              WISDOM • GUIDANCE • CLARITY
            </p>

            <h1 className="max-w-xl text-5xl font-semibold leading-tight md:text-7xl">
              Discover Your Path Through{" "}
              <span className="font-serif italic text-[#a27d3e]">
                Vedic Wisdom.
              </span>
            </h1>

            <p className="mt-7 max-w-xl text-base leading-8 text-[#716958]">
              Connect with experienced Gurujis and receive thoughtful
              astrological guidance. Ask our AI assistant your questions
              or book your consultation through a simple conversation.
            </p>

            <div className="mt-9 flex flex-wrap gap-4">
              <a
                href="#ai-chat"
                className="rounded-full bg-[#9c793b] px-7 py-4 text-sm font-semibold text-white shadow-sm hover:bg-[#80602d]"
              >
                Chat with AI Assistant →
              </a>

              <a
                href="#services"
                className="rounded-full border border-[#b69a68] px-7 py-4 text-sm font-semibold text-[#80602d] hover:bg-[#f2eadb]"
              >
                Explore Services
              </a>
            </div>

            <p className="mt-8 text-xs tracking-wide text-[#9b8a6a]">
              ✦ Traditional knowledge. Personal guidance.
            </p>
          </div>

          <div className="flex min-h-[300px] items-center justify-center rounded-[2rem] border border-[#e6d8bb] bg-gradient-to-br from-[#f4eddf] to-[#e9dcc1] p-10">
            <div className="text-center">
              <div className="text-8xl text-[#b18a48]">ॐ</div>
              <p className="mt-6 text-xs font-semibold tracking-[0.3em] text-[#927344]">
                ANCIENT WISDOM
              </p>
              <p className="mt-2 font-serif text-2xl italic text-[#77613d]">
                Timeless Guidance
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* SERVER STATUS */}
      {dataError && (
        <div className="mx-auto mt-6 max-w-7xl px-5">
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {dataError}
          </div>
        </div>
      )}

      {/* GURUJI NAME BOXES */}
      <section id="gurujis" className="mx-auto max-w-7xl px-6 py-20">
        <p className="text-xs font-semibold tracking-[0.25em] text-[#a27d3e]">
          YOUR GUIDES
        </p>

        <h2 className="mt-3 text-4xl font-semibold">
          Our <span className="font-serif italic text-[#a27d3e]">Gurujis</span>
        </h2>

        <p className="mt-4 max-w-2xl leading-7 text-[#716958]">
          Select your preferred Guruji to continue with your personal
          consultation through our AI assistant.
        </p>

        {dataLoading ? (
          <p className="mt-8 text-sm text-[#8b7959]">
            Loading Gurujis...
          </p>
        ) : (
          <div className="mt-10 grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
            {gurujis.map((guruji) => (
              <button
                key={guruji.id}
                type="button"
                disabled={chatLoading}
                onClick={() => selectGuruji(guruji)}
                className={`flex min-h-[76px] items-center justify-center rounded-xl border px-3 py-4 text-center text-sm font-semibold transition hover:-translate-y-1 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-50 ${
                  selectedGurujiId === guruji.id
                    ? "border-[#9c793b] bg-[#efe4ce] text-[#755522] ring-2 ring-[#c9b58e]"
                    : "border-[#e5dac5] bg-white text-[#403a30] hover:border-[#b69a68] hover:bg-[#fbf7ed]"
                }`}
              >
                {guruji.guruji_name}
              </button>
            ))}
          </div>
        )}

        <p className="mt-4 text-xs text-[#978a75]">
          Select a name to start your consultation.
        </p>
      </section>

      {/* SERVICES */}
      <section id="services" className="border-y border-[#eee4d1] bg-[#f5f0e6]">
        <div className="mx-auto max-w-7xl px-6 py-20">
          <p className="text-xs font-semibold tracking-[0.25em] text-[#a27d3e]">
            HOW WE CAN HELP
          </p>

          <h2 className="mt-3 text-4xl font-semibold">
            Our <span className="font-serif italic text-[#a27d3e]">Services</span>
          </h2>

          <p className="mt-4 max-w-2xl leading-7 text-[#716958]">
            Explore our consultation services. If your required service
            is not listed, you can tell the AI assistant your custom
            requirement.
          </p>

          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {services.map((service, index) => {
              const serviceName =
                service.service_name || service.name || "Consultation";

              const duration =
                service.duration_minutes || service.duration;

              return (
                <article
                  key={service.id}
                  className="rounded-2xl border border-[#e5dac5] bg-white p-6"
                >
                  <p className="text-xs tracking-widest text-[#a27d3e]">
                    {String(index + 1).padStart(2, "0")}
                  </p>

                  <div className="my-4 text-3xl text-[#b18a48]">
                    {["☼", "✧", "☽", "✦", "◎", "⌂"][index % 6]}
                  </div>

                  <h3 className="text-xl font-semibold">{serviceName}</h3>

                  <p className="mt-3 min-h-10 text-sm text-[#817766]">
                    {service.description ||
                      "Personal Vedic astrology consultation."}
                  </p>

                  {duration && (
                    <p className="mt-3 text-sm text-[#9b7a40]">
                      {duration} minutes
                    </p>
                  )}

                  <button
                    type="button"
                    onClick={() =>
                      openChatWithMessage(
                        `I want to book ${serviceName}`
                      )
                    }
                    className="mt-5 text-sm font-semibold text-[#9c793b] hover:underline"
                  >
                    Choose this service →
                  </button>
                </article>
              );
            })}

            <article className="rounded-2xl border border-dashed border-[#bba477] bg-[#fbf8f0] p-6">
              <p className="text-xs tracking-widest text-[#a27d3e]">
                {String(services.length + 1).padStart(2, "0")}
              </p>

              <div className="my-4 text-3xl text-[#b18a48]">✧</div>

              <h3 className="text-xl font-semibold">Other Service</h3>

              <p className="mt-3 min-h-10 text-sm text-[#817766]">
                Looking for a service that is not listed? Tell our AI
                assistant what consultation you need.
              </p>

              <p className="mt-3 text-sm text-[#9b7a40]">Custom request</p>

              <button
                type="button"
                onClick={() =>
                  openChatWithMessage(
                    "I need a consultation for a service not listed here."
                  )
                }
                className="mt-5 text-sm font-semibold text-[#9c793b] hover:underline"
              >
                Request custom service →
              </button>
            </article>
          </div>
        </div>
      </section>

      {/* WORKING HOURS */}
      <section id="hours" className="mx-auto max-w-7xl px-6 py-20">
        <p className="text-xs font-semibold tracking-[0.25em] text-[#a27d3e]">
          PLAN YOUR VISIT
        </p>

        <h2 className="mt-3 text-4xl font-semibold">
          Consultation <span className="font-serif italic text-[#a27d3e]">Hours</span>
        </h2>

        <p className="mt-4 max-w-2xl leading-7 text-[#716958]">
          Our consultation timings are managed through the database.
          Actual appointment slots are checked according to the selected
          Guruji&apos;s availability.
        </p>

        <div className="mt-8 max-w-2xl divide-y divide-[#e9dfca] rounded-2xl border border-[#e9dfca] bg-white px-6">
          {displayHours.map((item, index) => (
            <div
              key={`${item.day}-${index}`}
              className="flex items-center justify-between py-4"
            >
              <span className="font-medium">{item.day}</span>
              <span className="text-sm text-[#8c744b]">{item.time}</span>
            </div>
          ))}
        </div>
      </section>

      {/* AI CHAT */}
      <section
        id="ai-chat"
        className="border-y border-[#e8dcc5] bg-[#f3eddf] px-4 py-16 md:px-6 md:py-20"
      >
        <div className="mx-auto max-w-4xl">
          <div className="text-center">
            <p className="text-xs font-semibold tracking-[0.25em] text-[#a27d3e]">
              YOUR PERSONAL AI ASSISTANT
            </p>

            <h2 className="mt-3 text-4xl font-semibold">
              Chat with <span className="font-serif italic text-[#a27d3e]">Our AI</span>
            </h2>

            <p className="mx-auto mt-4 max-w-2xl leading-7 text-[#716958]">
              Ask astrology questions using our uploaded knowledge
              documents, or book an appointment through a simple
              conversation.
            </p>
          </div>

          <div className="mt-10 overflow-hidden rounded-3xl border border-[#e2d4b9] bg-white shadow-lg">

            {/* CHAT HEADER */}
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#eee5d6] bg-[#fcfaf5] px-5 py-5 md:px-7">
              <div className="flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-[#efe4ce] text-2xl text-[#a27d3e]">
                  ॐ
                </div>

                <div>
                  <h3 className="font-semibold">
                    Sastri Guruji AI Assistant
                  </h3>
                  <p className="text-xs text-[#8c806d]">
                    Astrology Questions &amp; Appointment Booking
                  </p>
                </div>
              </div>

              <button
                type="button"
                onClick={startNewChat}
                disabled={chatLoading}
                className="rounded-full border border-[#c9b58e] px-4 py-2 text-sm font-medium text-[#8c6d35] hover:bg-[#f5efe3] disabled:opacity-50"
              >
                New Chat ↻
              </button>
            </div>

            {/* CHAT MESSAGES */}
            <div
              className="h-[420px] space-y-5 overflow-y-auto bg-[#fffefa] p-4 md:p-7"
              aria-live="polite"
            >
              {chatMessages.map((message, index) => (
                <div
                  key={`${index}-${message.role}`}
                  className={`flex ${
                    message.role === "user"
                      ? "justify-end"
                      : "justify-start"
                  }`}
                >
                  {message.role === "assistant" && (
                    <div className="mr-2 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#efe4ce] text-lg text-[#a27d3e]">
                      ॐ
                    </div>
                  )}

                  <div
                    className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-7 ${
                      message.role === "user"
                        ? "rounded-br-sm bg-[#9c793b] text-white"
                        : "rounded-bl-sm border border-[#eee5d6] bg-[#f8f5ed] text-[#403a30]"
                    }`}
                  >
                    {message.content}
                  </div>
                </div>
              ))}

              {chatLoading && (
                <div className="flex items-center gap-3">
                  <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#efe4ce] text-lg text-[#a27d3e]">
                    ॐ
                  </div>
                  <div className="rounded-2xl bg-[#f8f5ed] px-4 py-3 text-sm text-[#8c806d]">
                    Thinking... Please wait.
                  </div>
                </div>
              )}

              <div ref={chatEndRef} />
            </div>

            {/* QUICK ACTIONS */}
            <div className="border-t border-[#eee5d6] bg-[#fcfaf5] px-4 py-4 md:px-6">
              <p className="mb-3 text-xs font-semibold tracking-wide text-[#8c806d]">
                QUICK ACTIONS
              </p>

              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={chatLoading}
                  onClick={() =>
                    void sendMessage("I want to book an appointment.")
                  }
                  className="rounded-full border border-[#c9b58e] bg-white px-4 py-2 text-xs font-medium text-[#80602d] hover:bg-[#f5efe3] disabled:opacity-50"
                >
                  Book an Appointment
                </button>

                <button
                  type="button"
                  disabled={chatLoading}
                  onClick={focusChatInput}
                  className="rounded-full border border-[#c9b58e] bg-white px-4 py-2 text-xs font-medium text-[#80602d] hover:bg-[#f5efe3] disabled:opacity-50"
                >
                  Ask Astrology Question
                </button>
              </div>
            </div>

            {/* MESSAGE INPUT */}
            <form
              onSubmit={handleChatSubmit}
              className="border-t border-[#e9dfca] bg-white p-4 md:p-6"
            >
              <label
                htmlFor="ai-chat-input"
                className="mb-2 block text-sm font-semibold text-[#514735]"
              >
                Type your message to AI Assistant
              </label>

              <div className="flex items-center gap-2">
                <input
                  ref={chatInputRef}
                  id="ai-chat-input"
                  type="text"
                  value={chatInput}
                  onChange={(event) => setChatInput(event.target.value)}
                  placeholder="Ask a question or say: I want to book an appointment..."
                  disabled={chatLoading}
                  autoComplete="off"
                  className="min-w-0 flex-1 rounded-full border border-[#d9c9a9] bg-[#fffefa] px-5 py-4 text-sm text-[#29251d] outline-none placeholder:text-[#a69a84] focus:border-[#a27d3e] focus:ring-2 focus:ring-[#a27d3e]/15 disabled:bg-gray-100"
                />

                <button
                  type="submit"
                  disabled={chatLoading || !chatInput.trim()}
                  className="shrink-0 rounded-full bg-[#9c793b] px-6 py-4 text-sm font-semibold text-white hover:bg-[#80602d] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {chatLoading ? "Sending..." : "Send"}
                </button>
              </div>

              {chatError && (
                <div className="mt-3 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                  {chatError}
                </div>
              )}

              <p className="mt-4 text-center text-xs leading-5 text-[#978a75]">
                Your conversation guides you through both astrology
                questions and appointment booking. Customer name and
                mobile number are required for booking. Date of birth
                and birthplace are optional.
              </p>
            </form>
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="bg-[#29251d] px-6 py-10 text-[#eee5d6]">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-5 text-center md:flex-row md:text-left">
          <a href="#home" className="flex items-center gap-3">
            <span className="text-3xl text-[#c5a66d]">ॐ</span>
            <span>
              <span className="block font-semibold tracking-[0.15em]">
                SASTRI GURUJI
              </span>
              <span className="block text-[10px] tracking-[0.2em] text-[#c5a66d]">
                VEDIC ASTROLOGY &amp; GUIDANCE
              </span>
            </span>
          </a>

          <p className="text-sm text-[#c5bba9]">
            Traditional wisdom for a more thoughtful tomorrow.
          </p>

          <p className="text-xs text-[#b9aa91]">
            © 2026 Sastri Guruji
          </p>
        </div>
      </footer>
    </main>
  );
}
