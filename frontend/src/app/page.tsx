
"use client";

import { useEffect, useMemo, useState, type FormEvent } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

type Guruji = {
  id: number;
  guruji_name: string;
  bio?: string;
  location?: string;
};

type Service = {
  id: number;
  service_name?: string;
  name?: string;
  title?: string;
  description?: string;
  duration_minutes?: number;
  price?: number;
  is_active?: boolean;
};

type WorkingHour = {
  id: number;
  day?: string;
  day_of_week?: string;
  start_time?: string;
  end_time?: string;
  is_available?: boolean;
};

const getServiceName = (service: Service) =>
  service.service_name || service.name || service.title || `Service ${service.id}`;

const getDay = (hour: WorkingHour) =>
  hour.day || hour.day_of_week || "Working day";

const getLocalDateString = (offsetDays = 0) => {
  const date = new Date();
  date.setDate(date.getDate() + offsetDays);

  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");

  return `${year}-${month}-${day}`;
};

export default function Home() {
  const [gurujis, setGurujis] = useState<Guruji[]>([]);
  const [services, setServices] = useState<Service[]>([]);
  const [hours, setHours] = useState<WorkingHour[]>([]);
  const [selectedGuruji, setSelectedGuruji] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState("");
  const [bookingMessage, setBookingMessage] = useState("");
  const [bookingError, setBookingError] = useState("");
  const [bookingLoading, setBookingLoading] = useState(false);

  const [tomorrow, setTomorrow] = useState("");
  const [yesterday, setYesterday] = useState("");
  const [currentYear, setCurrentYear] = useState("");

  const [form, setForm] = useState({
    customer_name: "",
    customer_dob: "",
    birthplace: "",
    customer_phone: "",
    customer_email: "",
    service_id: "",
    appointment_date: "",
    appointment_time: "",
    notes: "",
  });

  const selectedGurujiDetails = useMemo(
    () => gurujis.find((guruji) => guruji.id === selectedGuruji),
    [gurujis, selectedGuruji]
  );

  useEffect(() => {
    const tomorrowDate = getLocalDateString(1);
    const yesterdayDate = getLocalDateString(-1);

    setTomorrow(tomorrowDate);
    setYesterday(yesterdayDate);
    setCurrentYear(String(new Date().getFullYear()));

    setForm((previous) => ({
      ...previous,
      appointment_date: tomorrowDate,
    }));
  }, []);

  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true);
        setPageError("");

        const [gurujiResponse, serviceResponse, hoursResponse] =
          await Promise.all([
            fetch(`${API}/api/v1/gurujis`),
            fetch(`${API}/api/v1/services`),
            fetch(`${API}/api/v1/working-hours`),
          ]);

        if (!gurujiResponse.ok || !serviceResponse.ok || !hoursResponse.ok) {
          throw new Error("Unable to load information from the server.");
        }

        const [gurujiData, serviceData, hoursData] = await Promise.all([
          gurujiResponse.json(),
          serviceResponse.json(),
          hoursResponse.json(),
        ]);

        setGurujis(gurujiData);
        setServices(serviceData);
        setHours(hoursData);

        if (gurujiData.length > 0) {
          setSelectedGuruji(gurujiData[0].id);
        }
      } catch (error) {
        setPageError(
          error instanceof Error
            ? error.message
            : "Something went wrong while loading data."
        );
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, []);

  const updateForm = (field: string, value: string) => {
    setForm((previous) => ({ ...previous, [field]: value }));
  };

  async function submitBooking(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBookingMessage("");
    setBookingError("");

    if (!selectedGuruji) {
      setBookingError("Please select a Guruji.");
      return;
    }

    if (!/^[0-9]{10}$/.test(form.customer_phone)) {
      setBookingError("Mobile number must contain exactly 10 digits.");
      return;
    }

    if (!form.service_id) {
      setBookingError("Please select a service.");
      return;
    }

    if (!form.customer_dob || form.customer_dob >= getLocalDateString()) {
      setBookingError("Date of birth must be in the past.");
      return;
    }

    if (!form.appointment_date || form.appointment_date < getLocalDateString(1)) {
      setBookingError("Please select a future appointment date.");
      return;
    }

    setBookingLoading(true);

    try {
      const response = await fetch(`${API}/api/v1/appointments/book`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          customer_name: form.customer_name,
          guruji_id: selectedGuruji,
          service_id: Number(form.service_id),
          customer_dob: form.customer_dob,
          birthplace: form.birthplace,
          appointment_date: form.appointment_date,
          appointment_time: form.appointment_time,
          customer_phone: form.customer_phone,
          customer_email: form.customer_email || null,
          notes: form.notes || null,
        }),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof result.detail === "string"
            ? result.detail
            : "Booking could not be completed. Please check your details."
        );
      }

      setBookingMessage(
        "Your appointment request was submitted successfully."
      );

      setForm({
        customer_name: "",
        customer_dob: "",
        birthplace: "",
        customer_phone: "",
        customer_email: "",
        service_id: "",
        appointment_date: tomorrow,
        appointment_time: "",
        notes: "",
      });
    } catch (error) {
      setBookingError(
        error instanceof Error ? error.message : "Booking failed."
      );
    } finally {
      setBookingLoading(false);
    }
  }

  return (
    <main>
      <header className="site-header">
        <a className="brand" href="#">
          <span className="brand-symbol">ॐ</span>
          <span>
            <strong>SASTRI GURUJI</strong>
            <small>VEDIC ASTROLOGY & GUIDANCE</small>
          </span>
        </a>

        <nav className="nav-links">
          <a href="#home">Home</a>
          <a href="#gurujis">Our Gurujis</a>
          <a href="#services">Services</a>
          <a href="#hours">Timings</a>
        </nav>

        <a className="header-button" href="#booking">
          Book Consultation <span>↗</span>
        </a>
      </header>

      <section className="hero" id="home">
        <div className="hero-content">
          <div className="eyebrow">
            <span className="eyebrow-line" />
            WISDOM • GUIDANCE • CLARITY
          </div>

          <h1>
            Discover Your Path
            <br />
            Through <em>Vedic Wisdom.</em>
          </h1>

          <p>
            Connect with experienced Gurujis for thoughtful astrological
            guidance on life, relationships, career and your future.
          </p>

          <div className="hero-actions">
            <a href="#gurujis" className="primary-button">
              Meet Our Gurujis <span>→</span>
            </a>
            <a href="#services" className="text-button">
              Explore Services
            </a>
          </div>

          <div className="hero-note">
            <span>✦</span> Traditional knowledge. Personal guidance.
          </div>
        </div>

        <div className="hero-art" aria-label="Decorative astrology illustration">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="sun-disc">
            <span className="sun-symbol">ॐ</span>
          </div>
          <span className="star star-one">✦</span>
          <span className="star star-two">✧</span>
          <span className="star star-three">✦</span>
          <span className="art-caption">ANCIENT WISDOM · TIMELESS GUIDANCE</span>
        </div>

        <div className="hero-bottom">
          <span>01 / PERSONAL CONSULTATION</span>
          <span>ROOTED IN VEDIC TRADITION</span>
        </div>
      </section>

      {pageError && (
        <div className="notice error-notice">
          {pageError} Make sure your backend server is running.
        </div>
      )}

      <section className="section gurujis-section" id="gurujis">
        <div className="section-heading">
          <div>
            <div className="eyebrow">YOUR GUIDES</div>
            <h2>Meet Our <em>Gurujis</em></h2>
          </div>
          <p>
            Choose your Guruji and begin your journey towards clarity and
            understanding.
          </p>
        </div>

        {loading ? (
          <div className="loading-message">Loading Guruji profiles...</div>
        ) : gurujis.length === 0 ? (
          <div className="loading-message">No Guruji profiles found.</div>
        ) : (
          <div className="guruji-grid">
            {gurujis.map((guruji, index) => (
              <article
                className={`guruji-card ${selectedGuruji === guruji.id ? "selected-card" : ""}`}
                key={guruji.id}
              >
                <div className="guruji-art">
                  <span className="guruji-number">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <span className="guruji-om">ॐ</span>
                  <span className="guruji-art-label">VEDIC ASTROLOGY</span>
                </div>

                <div className="guruji-info">
                  <h3>{guruji.guruji_name}</h3>
                  <p>
                    {guruji.bio || "Vedic astrology and personal consultation."}
                  </p>
                  {guruji.location && (
                    <span className="guruji-location">⌖ {guruji.location}</span>
                  )}

                  <button
                    type="button"
                    className={
                      selectedGuruji === guruji.id
                        ? "select-button active-select"
                        : "select-button"
                    }
                    onClick={() => {
                      setSelectedGuruji(guruji.id);
                      document
                        .getElementById("booking")
                        ?.scrollIntoView({ behavior: "smooth" });
                    }}
                  >
                    {selectedGuruji === guruji.id
                      ? "Selected ✓"
                      : "Choose Guruji →"}
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="services-section" id="services">
        <div className="section section-inner">
          <div className="section-heading">
            <div>
              <div className="eyebrow">HOW WE CAN HELP</div>
              <h2>Our <em>Services</em></h2>
            </div>
            <p>
              Explore our consultation services and choose the guidance that
              best suits your needs.
            </p>
          </div>

          {loading ? (
            <div className="loading-message">Loading services...</div>
          ) : (
            <div className="services-grid">
              {services
                .filter((service) => service.is_active !== false)
                .map((service, index) => (
                  <article className="service-card" key={service.id}>
                    <span className="service-index">
                      0{index + 1}
                    </span>
                    <div className="service-icon">
                      {["☼", "✧", "☽", "✦", "◎", "⌂"][index % 6]}
                    </div>
                    <h3>{getServiceName(service)}</h3>
                    <p>
                      {service.description ||
                        "Personalized guidance based on traditional Vedic knowledge."}
                    </p>
                    {service.duration_minutes && (
                      <span className="service-duration">
                        {service.duration_minutes} minutes
                      </span>
                    )}
                    <button
                      type="button"
                      className="service-link"
                      onClick={() => {
                        updateForm("service_id", String(service.id));
                        document
                          .getElementById("booking")
                          ?.scrollIntoView({ behavior: "smooth" });
                      }}
                    >
                      Book this service →
                    </button>
                  </article>
                ))}
            </div>
          )}
        </div>
      </section>

      <section className="section hours-section" id="hours">
        <div className="hours-intro">
          <div className="eyebrow">PLAN YOUR VISIT</div>
          <h2>Consultation <em>Hours</em></h2>
          <p>
            Find a convenient time for your consultation. Appointments are
            subject to availability.
          </p>
        </div>

        <div className="hours-list">
          {loading ? (
            <p>Loading working hours...</p>
          ) : (
            hours.map((hour) => (
              <div className="hour-row" key={hour.id}>
                <strong>{getDay(hour)}</strong>
                {hour.is_available === false ? (
                  <span className="closed-label">Closed</span>
                ) : (
                  <span>
                    {hour.start_time || "—"} – {hour.end_time || "—"}
                  </span>
                )}
              </div>
            ))
          )}
        </div>
      </section>

      <section className="booking-section" id="booking">
        <div className="booking-layout">
          <div className="booking-intro">
            <div className="eyebrow">BEGIN YOUR JOURNEY</div>
            <h2>Book Your <em>Consultation</em></h2>
            <p>
              Share your details and preferred appointment time. Our system
              will check availability for your selected Guruji.
            </p>

            <div className="selected-guruji-box">
              <span className="selected-icon">ॐ</span>
              <div>
                <small>YOUR SELECTED GURUJI</small>
                <strong>
                  {selectedGurujiDetails?.guruji_name || "Select a Guruji"}
                </strong>
              </div>
            </div>

            <div className="booking-points">
              <p>✦ Your mobile number is required for booking.</p>
              <p>✦ Email is optional.</p>
              <p>✦ Your appointment is confirmed only after successful submission.</p>
            </div>
          </div>

          <form className="booking-form" onSubmit={submitBooking}>
            <div className="form-heading">
              <span>01 — YOUR DETAILS</span>
              <h3>Appointment Request</h3>
            </div>

            <div className="form-grid">
              <label>
                Full Name *
                <input
                  required
                  maxLength={150}
                  value={form.customer_name}
                  onChange={(e) => updateForm("customer_name", e.target.value)}
                  placeholder="Enter your full name"
                />
              </label>

              <label>
                Date of Birth *
                <input
                  type="date"
                  required
                  max={yesterday}
                  value={form.customer_dob}
                  onChange={(e) => updateForm("customer_dob", e.target.value)}
                />
              </label>

              <label>
                Birthplace *
                <input
                  required
                  maxLength={250}
                  value={form.birthplace}
                  onChange={(e) => updateForm("birthplace", e.target.value)}
                  placeholder="City or place of birth"
                />
              </label>

              <label>
                Mobile Number *
                <input
                  required
                  type="tel"
                  inputMode="numeric"
                  maxLength={10}
                  value={form.customer_phone}
                  onChange={(e) =>
                    updateForm(
                      "customer_phone",
                      e.target.value.replace(/[^0-9]/g, "").slice(0, 10)
                    )
                  }
                  placeholder="10-digit mobile number"
                />
              </label>

              <label>
                Email Address
                <input
                  type="email"
                  value={form.customer_email}
                  onChange={(e) => updateForm("customer_email", e.target.value)}
                  placeholder="Email (optional)"
                />
              </label>

              <label>
                Select Service *
                <select
                  required
                  value={form.service_id}
                  onChange={(e) => updateForm("service_id", e.target.value)}
                >
                  <option value="">Choose a service</option>
                  {services
                    .filter((service) => service.is_active !== false)
                    .map((service) => (
                      <option value={service.id} key={service.id}>
                        {getServiceName(service)}
                      </option>
                    ))}
                </select>
              </label>

              <label>
                Appointment Date *
                <input
                  type="date"
                  required
                  min={tomorrow}
                  value={form.appointment_date}
                  onChange={(e) =>
                    updateForm("appointment_date", e.target.value)
                  }
                />
              </label>

              <label>
                Preferred Time *
                <input
                  type="time"
                  required
                  value={form.appointment_time}
                  onChange={(e) =>
                    updateForm("appointment_time", e.target.value)
                  }
                />
              </label>

              <label className="full-field">
                Notes / Reason for Consultation
                <textarea
                  rows={3}
                  value={form.notes}
                  onChange={(e) => updateForm("notes", e.target.value)}
                  placeholder="Tell us briefly what you would like guidance on (optional)"
                />
              </label>
            </div>

            {bookingError && (
              <div className="notice error-notice">{bookingError}</div>
            )}

            {bookingMessage && (
              <div className="notice success-notice">{bookingMessage}</div>
            )}

            <button
              className="submit-button"
              type="submit"
              disabled={bookingLoading || loading || !tomorrow}
            >
              {bookingLoading ? "Submitting..." : "Submit Appointment Request →"}
            </button>

            <p className="form-footnote">
              * Required fields. Your booking is subject to server confirmation.
            </p>
          </form>
        </div>
      </section>

      <footer className="site-footer">
        <a className="brand footer-brand" href="#home">
          <span className="brand-symbol">ॐ</span>
          <span>
            <strong>SASTRI GURUJI</strong>
            <small>VEDIC ASTROLOGY & GUIDANCE</small>
          </span>
        </a>
        <p>Traditional wisdom for a more thoughtful tomorrow.</p>
        <span className="copyright">
          © {currentYear || "Sastri Guruji"} Sastri Guruji
        </span>
      </footer>
    </main>
  );
}
