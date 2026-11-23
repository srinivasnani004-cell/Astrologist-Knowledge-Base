
"use client";

import { useState } from "react";

const menuItems = [
  { name: "Dashboard", icon: "⌂" },
  { name: "Business Profile", icon: "♙" },
  { name: "Services", icon: "✧" },
  { name: "Working Hours", icon: "◷" },
  { name: "Appointments", icon: "▣" },
  { name: "Knowledge Base", icon: "▤" },
  { name: "AI Assistant", icon: "✳" },
];

const appointments = [
  { name: "Rahul Sharma", service: "Kundli Analysis", date: "Today, 10:00 AM", status: "Confirmed" },
  { name: "Priya Reddy", service: "Marriage Prediction", date: "Today, 11:30 AM", status: "Pending" },
  { name: "Arjun Kumar", service: "Career Astrology", date: "Tomorrow, 09:00 AM", status: "Confirmed" },
  { name: "Sneha Patel", service: "Horoscope Reading", date: "Tomorrow, 02:00 PM", status: "Pending" },
];

const services = [
  { name: "Kundli Analysis", icon: "✧", description: "Detailed birth chart analysis" },
  { name: "Marriage Prediction", icon: "♡", description: "Marriage compatibility guidance" },
  { name: "Career Astrology", icon: "☼", description: "Career and professional guidance" },
  { name: "Horoscope Reading", icon: "☾", description: "Personal horoscope consultation" },
];

export default function Home() {
  const [activePage, setActivePage] = useState("Dashboard");

  return (
    <div className="min-h-screen bg-[#f7f6fb] text-gray-800 md:flex">

      {/* Sidebar */}
      <aside className="w-full bg-[#211638] text-white md:min-h-screen md:w-64 md:shrink-0">
        <div className="border-b border-white/10 px-6 py-6">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#a78bfa] text-2xl">
              ✨
            </div>
            <div>
              <h1 className="text-lg font-bold">AstroConnect</h1>
              <p className="text-xs text-purple-200">Astrologer Dashboard</p>
            </div>
          </div>
        </div>

        <div className="px-4 py-5">
          <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-widest text-purple-300">
            Main Menu
          </p>

          <nav className="grid grid-cols-2 gap-2 md:grid-cols-1">
            {menuItems.map((item) => (
              <button
                key={item.name}
                onClick={() => setActivePage(item.name)}
                className={`flex items-center gap-3 rounded-xl px-4 py-3 text-left text-sm transition ${
                  activePage === item.name
                    ? "bg-[#8061c9] text-white shadow-lg"
                    : "text-purple-100 hover:bg-white/10"
                }`}
              >
                <span className="text-xl">{item.icon}</span>
                {item.name}
              </button>
            ))}
          </nav>
        </div>

        <div className="mx-4 mb-5 rounded-xl border border-white/10 bg-white/5 p-4">
          <p className="text-sm font-semibold">Need assistance?</p>
          <p className="mt-1 text-xs leading-5 text-purple-200">
            Your AI assistant helps customers with astrology questions and bookings.
          </p>
          <button
            onClick={() => setActivePage("AI Assistant")}
            className="mt-3 rounded-lg bg-white px-3 py-2 text-xs font-semibold text-[#39245e]"
          >
            Open AI Assistant
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="min-w-0 flex-1 p-5 md:p-8">

        {/* Header */}
        <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm text-gray-500">Welcome back!</p>
            <h2 className="mt-1 text-2xl font-bold text-[#281b40]">
              {activePage}
            </h2>
            <p className="mt-1 text-sm text-gray-500">
              Manage your astrology consultation business.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              aria-label="Notifications"
              className="rounded-xl border border-gray-200 bg-white p-3 text-lg shadow-sm"
            >
              ♧
            </button>
            <div className="flex items-center gap-3 rounded-xl border border-gray-200 bg-white p-2 pr-4 shadow-sm">
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-purple-100 font-bold text-purple-700">
                A
              </div>
              <div>
                <p className="text-sm font-semibold">Astrologer</p>
                <p className="text-xs text-gray-500">Administrator</p>
              </div>
            </div>
          </div>
        </header>

        {/* Dashboard */}
        {activePage === "Dashboard" && (
          <>
            <section className="mb-8 grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
              {[
                { title: "Total Appointments", value: "24", icon: "▣", color: "bg-purple-100 text-purple-700", note: "All bookings" },
                { title: "Today's Bookings", value: "05", icon: "◷", color: "bg-blue-100 text-blue-700", note: "Scheduled today" },
                { title: "Our Services", value: "06", icon: "✧", color: "bg-amber-100 text-amber-700", note: "Available services" },
                { title: "Knowledge Documents", value: "12", icon: "▤", color: "bg-green-100 text-green-700", note: "Uploaded documents" },
              ].map((card) => (
                <div key={card.title} className="rounded-2xl border border-gray-100 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-gray-500">{card.title}</p>
                    <span className={`flex h-10 w-10 items-center justify-center rounded-xl text-xl ${card.color}`}>
                      {card.icon}
                    </span>
                  </div>
                  <h3 className="mt-4 text-3xl font-bold text-[#281b40]">{card.value}</h3>
                  <p className="mt-1 text-xs text-gray-400">{card.note}</p>
                </div>
              ))}
            </section>

            <section className="mb-8 grid gap-5 lg:grid-cols-3">
              <div className="rounded-2xl bg-gradient-to-r from-[#39245e] to-[#8061c9] p-7 text-white lg:col-span-2">
                <p className="text-sm text-purple-100">Your Astrology Business</p>
                <h3 className="mt-3 text-2xl font-bold">Welcome to AstroConnect ✨</h3>
                <p className="mt-2 max-w-lg text-sm leading-6 text-purple-100">
                  Manage customer appointments, astrology services and your knowledge base from one place.
                </p>
                <button
                  onClick={() => setActivePage("Appointments")}
                  className="mt-5 rounded-xl bg-white px-5 py-3 text-sm font-semibold text-[#39245e] hover:bg-purple-50"
                >
                  View Appointments →
                </button>
              </div>

              <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm">
                <h3 className="font-bold text-[#281b40]">AI Assistant</h3>
                <div className="my-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-purple-100 text-3xl">
                  ✨
                </div>
                <p className="text-sm text-gray-600">Your virtual assistant is ready to help customers.</p>
                <button
                  onClick={() => setActivePage("AI Assistant")}
                  className="mt-4 w-full rounded-xl bg-[#39245e] px-4 py-3 text-sm font-semibold text-white hover:bg-[#51347f]"
                >
                  Manage Assistant
                </button>
              </div>
            </section>

            <section className="grid gap-5 lg:grid-cols-3">
              <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm lg:col-span-2">
                <div className="mb-5 flex items-center justify-between">
                  <h3 className="font-bold text-[#281b40]">Recent Appointments</h3>
                  <button onClick={() => setActivePage("Appointments")} className="text-sm font-semibold text-purple-700">
                    View All →
                  </button>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[550px] text-left text-sm">
                    <thead>
                      <tr className="border-b text-xs text-gray-400">
                        <th className="pb-3 font-medium">CUSTOMER</th>
                        <th className="pb-3 font-medium">SERVICE</th>
                        <th className="pb-3 font-medium">DATE</th>
                        <th className="pb-3 font-medium">STATUS</th>
                      </tr>
                    </thead>
                    <tbody>
                      {appointments.slice(0, 3).map((appointment) => (
                        <tr key={appointment.name} className="border-b last:border-0">
                          <td className="py-4 font-semibold">{appointment.name}</td>
                          <td className="py-4 text-gray-500">{appointment.service}</td>
                          <td className="py-4 text-gray-500">{appointment.date}</td>
                          <td className="py-4">
                            <span className={`rounded-full px-3 py-1 text-xs font-semibold ${
                              appointment.status === "Confirmed"
                                ? "bg-green-100 text-green-700"
                                : "bg-amber-100 text-amber-700"
                            }`}>
                              {appointment.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm">
                <h3 className="mb-5 font-bold text-[#281b40]">Quick Actions</h3>
                {[
                  ["＋", "Add Appointment", "Appointments"],
                  ["✧", "Manage Services", "Services"],
                  ["▤", "Upload Documents", "Knowledge Base"],
                  ["⚙", "Business Settings", "Business Profile"],
                ].map(([icon, label, page]) => (
                  <button
                    key={label}
                    onClick={() => setActivePage(page)}
                    className="mb-3 flex w-full items-center gap-3 rounded-xl bg-[#f7f5fc] p-3 text-left text-sm font-medium hover:bg-purple-100"
                  >
                    <span className="text-lg text-purple-700">{icon}</span>
                    {label}
                  </button>
                ))}
              </div>
            </section>
          </>
        )}

        {/* Appointments */}
        {activePage === "Appointments" && (
          <section className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm">
            <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-bold">Appointment Management</h3>
                <p className="mt-1 text-sm text-gray-500">Review customer bookings.</p>
              </div>
              <button className="rounded-xl bg-[#39245e] px-4 py-3 text-sm font-semibold text-white">
                + Add Appointment
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[550px] text-left text-sm">
                <thead className="bg-[#f7f5fc] text-xs text-gray-500">
                  <tr>
                    <th className="p-4">Customer</th>
                    <th className="p-4">Service</th>
                    <th className="p-4">Date & Time</th>
                    <th className="p-4">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {appointments.map((item) => (
                    <tr key={item.name} className="border-b">
                      <td className="p-4 font-semibold">{item.name}</td>
                      <td className="p-4">{item.service}</td>
                      <td className="p-4">{item.date}</td>
                      <td className="p-4">{item.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {/* Services */}
        {activePage === "Services" && (
          <section className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {services.map((service) => (
              <div key={service.name} className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm">
                <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-purple-100 text-2xl text-purple-700">
                  {service.icon}
                </div>
                <h3 className="font-bold">{service.name}</h3>
                <p className="mt-2 text-sm text-gray-500">{service.description}</p>
              </div>
            ))}
          </section>
        )}

        {/* Other sections */}
        {!["Dashboard", "Appointments", "Services"].includes(activePage) && (
          <section className="rounded-2xl border border-gray-100 bg-white p-8 shadow-sm">
            <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-purple-100 text-3xl text-purple-700">
              {menuItems.find((item) => item.name === activePage)?.icon}
            </div>
            <h3 className="text-xl font-bold text-[#281b40]">{activePage}</h3>
            <p className="mt-2 max-w-xl text-sm leading-6 text-gray-500">
              This section is part of your single astrologer management dashboard. We will build its functionality and connect it to your backend in the next development steps.
            </p>
          </section>
        )}

        <footer className="mt-8 border-t border-gray-200 pt-5 text-center text-xs text-gray-400">
          AstroConnect · Single Astrologer Management System
        </footer>
      </main>
    </div>
  );
}
