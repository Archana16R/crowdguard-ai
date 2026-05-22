import { useEffect, useState, useRef } from "react";
import "./App.css";
import alarmSound from "./assets/alarm.mp3";

import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid
} from "recharts";

function App() {
  const backendURL = "http://127.0.0.1:8000";

  // ===================== NAVIGATION =====================
  const [page, setPage] = useState("landing"); // landing | dashboard

  // ===================== DATA =====================
  const [stats, setStats] = useState({
    people_count: 0,
    forecast: 0,
    panic_score: 0,
    alert: "NORMAL"
  });

  const [history, setHistory] = useState([]);
  const [incidentLogs, setIncidentLogs] = useState([]);
  const [mailLogs, setMailLogs] = useState([]);
  const [showPopup, setShowPopup] = useState(false);

  const alarmRef = useRef(new Audio(alarmSound));

  // ===================== FETCH DATA =====================
  useEffect(() => {
    if (page !== "dashboard") return;

    const fetchData = async () => {
      try {
        const res = await fetch(`${backendURL}/stats`);
        const data = await res.json();

        setStats(data);

        // HISTORY GRAPH
        setHistory((prev) => [
          ...prev.slice(-25),
          {
            time: new Date().toLocaleTimeString(),
            people: data.people_count || 0,
            panic: data.panic_score || 0
          }
        ]);

        // ================= HIGH PANIC EVENT =================
        if (data.alert === "HIGH PANIC") {
          setShowPopup(true);

          alarmRef.current.play().catch(() => {});

          // INCIDENT LOG
          setIncidentLogs((prev) => [
            {
              time: new Date().toLocaleTimeString(),
              people: data.people_count,
              panic: Number(data.panic_score).toFixed(2),
              alert: data.alert
            },
            ...prev.slice(0, 9)
          ]);

          // EMAIL HISTORY LOG (SIMULATED)
          setMailLogs((prev) => [
            {
              time: new Date().toLocaleTimeString(),
              to: "security team",
              people: data.people_count,
              panic: Number(data.panic_score).toFixed(2),
              status: "SENT"
            },
            ...prev.slice(0, 9)
          ]);
        }

      } catch (err) {
        console.log("API Error:", err);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 2000);

    return () => clearInterval(interval);
  }, [page]);

  // ===================== RISK LEVEL =====================
  const getRiskLevel = () => {
    if (stats.panic_score > 0.2)
      return { text: "🔴 HIGH PANIC", color: "#ff3b3b" };

    if (stats.people_count > 50)
      return { text: "🟠 HIGH CROWD", color: "#ff9800" };

    if (stats.people_count > 30)
      return { text: "🟡 MEDIUM RISK", color: "#ffd600" };

    return { text: "🟢 LOW RISK", color: "#00e676" };
  };

  const risk = getRiskLevel();

  return (
    <div className="dashboard">

      {/* ================= LANDING PAGE ================= */}
      {page === "landing" && (
        <div className="landing">
          <h1>🚨 CrowdGuard AI</h1>
          <p>Smart Crowd Monitoring & Panic Detection System</p>
          <p>             Developed by : Team SafeSphere</p>

          <button onClick={() => setPage("dashboard")}>
            Get Started
          </button>
        </div>
      )}

      {/* ================= DASHBOARD ================= */}
      {page === "dashboard" && (
        <>
          {/* HEADER */}
          <div className="header">
            <div>
              <h1>🚨 CrowdGuard AI</h1>
              <p>Real-time Crowd Monitoring System</p>
            </div>

            <button onClick={() => setPage("landing")}>
              Logout
            </button>
          </div>

          {/* POPUP ALERT */}
          {showPopup && (
            <div className="popup-overlay">
              <div className="popup">
                <h2>🚨 HIGH PANIC DETECTED</h2>
                <button onClick={() => setShowPopup(false)}>
                  Close
                </button>
              </div>
            </div>
          )}

          {/* TOP SECTION */}
          <div className="top-section">

            {/* VIDEO */}
            <div className="video-card">
              <h2>📹 Live Camera Feed</h2>
              <img
                src={`${backendURL}/video_feed`}
                className="live-video"
                alt="live"
              />
            </div>

            {/* RISK PANEL */}
            <div className="risk-panel">

              <div className="risk-box">
                <h3>Threat Level</h3>
                <h2 style={{ color: risk.color }}>
                  {risk.text}
                </h2>
              </div>

              <div className="risk-box">
                <h3>Panic Score</h3>
                <h1>{Number(stats.panic_score).toFixed(2)}</h1>
              </div>

              <div className="risk-box">
                <h3>Forecast</h3>
                <h1>{Number(stats.forecast).toFixed(2)}</h1>
              </div>

            </div>
          </div>

          {/* STATS */}
          <div className="stats-grid">

            <div className="card">
              <h3>👥 People Count</h3>
              <h1>{stats.people_count}</h1>
            </div>

            <div className="card">
              <h3>📊 Forecast</h3>
              <h1>{Number(stats.forecast).toFixed(2)}</h1>
            </div>

            <div className="card">
              <h3>⚠ Panic Score</h3>
              <h1>{Number(stats.panic_score).toFixed(2)}</h1>
            </div>

            <div className="card blinking">
              <h3>🚨 Alert</h3>
              <h1>{stats.alert}</h1>
            </div>

          </div>

          {/* GRAPH */}
          <div className="graph-card">
            <h2>📈 Live Crowd Analytics</h2>

            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={history}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip />
                <Line dataKey="people" stroke="#00c2ff" />
                <Line dataKey="panic" stroke="#ff3b3b" />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* INCIDENT LOGS */}
          <div className="logs-card">
            <h2>📋 Incident Logs</h2>
            <table>
              <thead>
                <tr>
                  <th>Time</th>
                  <th>People</th>
                  <th>Panic</th>
                  <th>Alert</th>
                </tr>
              </thead>
              <tbody>
                {incidentLogs.map((log, i) => (
                  <tr key={i}>
                    <td>{log.time}</td>
                    <td>{log.people}</td>
                    <td>{log.panic}</td>
                    <td>{log.alert}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* EMAIL HISTORY */}
          <div className="logs-card">
            <h2>📧 Email Alert History</h2>
            <table>
              <thead>
                <tr>
                  <th>Time</th>
                  <th>To</th>
                  <th>People</th>
                  <th>Panic</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {mailLogs.map((log, i) => (
                  <tr key={i}>
                    <td>{log.time}</td>
                    <td>{log.to}</td>
                    <td>{log.people}</td>
                    <td>{log.panic}</td>
                    <td style={{ color: "lime" }}>{log.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

        </>
      )}
    </div>
  );
}

export default App;