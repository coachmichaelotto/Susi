import React, { useState, useRef, useEffect } from 'react';
import { ConversationProvider, useConversation } from '@elevenlabs/react';
import './SusiAgent.css';

const VACATION_AGENT_ID = import.meta.env.VITE_VACATION_AGENT_ID || 'agent_2101kzttd6y0fd0agf02sx7a4czc';

const VACATION_START = new Date('2026-08-14');
const VACATION_END = new Date('2026-09-07');
const RETURN_DATE = '8. September 2026';

function isInVacation() {
  const now = new Date();
  return now >= VACATION_START && now <= VACATION_END;
}

const MAX_RECONNECT_ATTEMPTS = 5;
const BASE_DELAY_MS = 1000;
const MAX_DELAY_MS = 8000;
// Nach so vielen WebRTC-Abbrüchen (nach erfolgreichem Verbinden) auf WebSocket wechseln
const WEBRTC_DROPS_BEFORE_FALLBACK = 2;

const TRANSPORT_LABEL = { webrtc: 'WebRTC', websocket: 'WebSocket (Ausweichmodus)' };

function getWeakNetwork() {
  const c = typeof navigator !== 'undefined' ? navigator.connection : undefined;
  if (!c) return false;
  return c.effectiveType === '2g' || c.effectiveType === 'slow-2g' ||
    (typeof c.downlink === 'number' && c.downlink > 0 && c.downlink < 1);
}

function isMicError(error) {
  const name = error?.name;
  return name === 'NotAllowedError' || name === 'PermissionDeniedError' ||
    name === 'SecurityError';
}

function SusiAgentInner() {
  const [messages, setMessages] = useState([]);
  const [userInput, setUserInput] = useState('');
  const [bookedAppointments, setBookedAppointments] = useState([]);
  const [transport, setTransport] = useState('webrtc');
  const [reconnect, setReconnect] = useState(null); // { attempt } | null
  const [isOnline, setIsOnline] = useState(
    typeof navigator === 'undefined' ? true : navigator.onLine
  );
  const [weakNetwork, setWeakNetwork] = useState(getWeakNetwork);
  const messagesEndRef = useRef(null);

  // Refs, damit Callbacks nie auf veraltete Werte zugreifen
  const userEndedRef = useRef(false);       // Nutzer hat bewusst beendet
  const unmountedRef = useRef(false);
  const timerRef = useRef(null);            // geplanter Reconnect
  const attemptRef = useRef(0);             // Reconnect-Versuche seit letztem Erfolg
  const transportRef = useRef('webrtc');
  const webrtcDropsRef = useRef(0);
  const startingRef = useRef(false);        // Verbindungsaufbau läuft
  const pendingReconnectRef = useRef(false); // Reconnect wartet auf Netz
  const sessionActiveRef = useRef(false);   // Reconnect-Zyklus oder Gespräch aktiv
  const startRef = useRef(null);

  const addMessage = (type, text) => setMessages(prev => [...prev, { type, text }]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const clearTimer = () => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  };

  const setTransportBoth = (t) => {
    transportRef.current = t;
    setTransport(t);
  };

  const handleToolResponse = (tool) => {
    if (!tool || tool.tool_name !== 'book_appointment') return;
    const raw = tool.response ?? tool.tool_response ?? tool.result;
    if (!raw) return;
    try {
      const result = typeof raw === 'string' ? JSON.parse(raw) : raw;
      if (result.success || result.status === 'booked') {
        setBookedAppointments(prev => [...prev, {
          name: result.customer_name || '',
          datetime: result.datetime || result.slot || '',
          concern: result.concern || '',
          timestamp: new Date().toLocaleString('de-DE')
        }]);
      }
    } catch {
      // Tool-Antwort kein JSON — ignorieren
    }
  };

  // Verbindung ist fehlgeschlagen oder unerwartet abgebrochen -> erneut versuchen
  const scheduleReconnect = ({ duringStart }) => {
    if (userEndedRef.current || unmountedRef.current) return;
    if (timerRef.current) return; // es ist bereits ein Versuch geplant

    // Transport-Fallback: Start-Fehler sofort, Abbrüche nach mehrfachem Auftreten
    if (transportRef.current === 'webrtc') {
      webrtcDropsRef.current += 1;
      if (duringStart || webrtcDropsRef.current >= WEBRTC_DROPS_BEFORE_FALLBACK) {
        setTransportBoth('websocket');
        addMessage('system', 'WebRTC instabil – wechsle auf WebSocket (robuster bei schwachem WLAN).');
      }
    }

    if (attemptRef.current >= MAX_RECONNECT_ATTEMPTS) {
      sessionActiveRef.current = false;
      pendingReconnectRef.current = false;
      setReconnect(null);
      addMessage('error', 'Verbindung konnte nicht wiederhergestellt werden. Bitte Netzwerk prüfen und das Gespräch neu starten.');
      return;
    }

    attemptRef.current += 1;
    const attempt = attemptRef.current;
    setReconnect({ attempt });

    if (!navigator.onLine) {
      pendingReconnectRef.current = true;
      attemptRef.current -= 1; // Offline-Zeit zählt nicht als Versuch
      addMessage('system', 'Verbindung unterbrochen – warte auf Netzwerk…');
      return;
    }

    const delay = Math.min(BASE_DELAY_MS * 2 ** (attempt - 1), MAX_DELAY_MS);
    addMessage('system', `Verbindung unterbrochen – neuer Versuch (${attempt}/${MAX_RECONNECT_ATTEMPTS})…`);
    timerRef.current = setTimeout(() => {
      timerRef.current = null;
      if (userEndedRef.current || unmountedRef.current) return;
      if (!navigator.onLine) {
        pendingReconnectRef.current = true;
        return;
      }
      startRef.current?.();
    }, delay);
  };

  const conversation = useConversation({
    onConnect: () => {
      startingRef.current = false;
      attemptRef.current = 0;
      pendingReconnectRef.current = false;
      sessionActiveRef.current = true;
      setReconnect(null);
      addMessage('system', 'Verbunden mit Susi Urlaubsvertretung');
    },
    // details.reason: 'user' (endSession), 'agent' (Agent beendet Gespräch), 'error' (Abbruch)
    onDisconnect: (details) => {
      startingRef.current = false;
      const reason = details?.reason;
      if (userEndedRef.current || reason === 'user') {
        sessionActiveRef.current = false;
        addMessage('system', 'Gespräch beendet');
        return;
      }
      if (reason === 'agent') {
        sessionActiveRef.current = false;
        setReconnect(null);
        addMessage('system', 'Gespräch beendet');
        return;
      }
      // 'error' oder unbekannter Grund -> unerwarteter Abbruch
      scheduleReconnect({ duringStart: false });
    },
    onMessage: (message) => {
      // Aktuelles Format: { message, role: 'user' | 'agent' }
      if (typeof message?.message === 'string' && message.role) {
        addMessage(message.role === 'user' ? 'user' : 'agent', message.message);
        scrollToBottom();
        return;
      }
      // Älteres Format
      if (message?.user_transcription_event) {
        addMessage('user', message.user_transcription_event.user_transcript);
        scrollToBottom();
      }
      if (message?.agent_response_event) {
        addMessage('agent', message.agent_response_event.agent_response);
        scrollToBottom();
      }
      if (message?.agent_tool_response) {
        handleToolResponse(message.agent_tool_response);
      }
    },
    onAgentToolResponse: handleToolResponse,
    onError: (error) => {
      const text = typeof error === 'string' ? error : error?.message || 'Unbekannter Fehler';
      if (startingRef.current) {
        // Verbindungsaufbau fehlgeschlagen
        startingRef.current = false;
        addMessage('error', `Verbindungsfehler: ${text}`);
        scheduleReconnect({ duringStart: true });
        return;
      }
      addMessage('error', `Fehler: ${text}`);
    },
  });

  const beginConnection = () => {
    if (userEndedRef.current || unmountedRef.current) return;
    startingRef.current = true;
    try {
      conversation.startSession({
        agentId: VACATION_AGENT_ID,
        connectionType: transportRef.current,
      });
    } catch (error) {
      startingRef.current = false;
      addMessage('error', `Verbindungsfehler: ${error?.message || error}`);
      scheduleReconnect({ duringStart: true });
    }
  };
  // Immer die aktuelle Version für Timer/Netzwerk-Callbacks bereithalten
  startRef.current = beginConnection;

  const startConversation = async () => {
    userEndedRef.current = false;
    clearTimer();
    attemptRef.current = 0;
    webrtcDropsRef.current = 0;
    pendingReconnectRef.current = false;
    setReconnect(null);
    setTransportBoth('webrtc');

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach(t => t.stop()); // nur Berechtigung prüfen
    } catch (error) {
      if (isMicError(error)) {
        addMessage('error', 'Mikrofon-Zugriff verweigert. Bitte Berechtigung im Browser erlauben.');
      } else if (error?.name === 'NotFoundError' || error?.name === 'OverconstrainedError') {
        addMessage('error', 'Kein Mikrofon gefunden. Bitte ein Mikrofon anschließen.');
      } else {
        addMessage('error', `Mikrofon konnte nicht gestartet werden: ${error?.message || error}`);
      }
      return;
    }

    sessionActiveRef.current = true;
    beginConnection();
  };

  const endConversation = () => {
    userEndedRef.current = true;
    sessionActiveRef.current = false;
    pendingReconnectRef.current = false;
    clearTimer();
    const wasReconnecting = reconnect !== null;
    setReconnect(null);
    conversation.endSession();
    if (wasReconnecting && conversation.status !== 'connected') {
      addMessage('system', 'Wiederverbindung abgebrochen');
    }
  };

  // Netzwerk-Überwachung. Cleanup macht den Effekt StrictMode-sicher.
  useEffect(() => {
    unmountedRef.current = false;

    const handleOnline = () => {
      setIsOnline(true);
      if (pendingReconnectRef.current && !userEndedRef.current) {
        pendingReconnectRef.current = false;
        addMessage('system', 'Netzwerk wieder verfügbar – verbinde neu…');
        clearTimer();
        startRef.current?.();
      }
    };
    const handleOffline = () => {
      setIsOnline(false);
      clearTimer(); // Retries pausieren
      if (sessionActiveRef.current && reconnectActive()) {
        pendingReconnectRef.current = true;
      }
    };
    const reconnectActive = () => attemptRef.current > 0;
    const handleConnChange = () => setWeakNetwork(getWeakNetwork());

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    const conn = navigator.connection;
    conn?.addEventListener?.('change', handleConnChange);

    return () => {
      unmountedRef.current = true;
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
      conn?.removeEventListener?.('change', handleConnChange);
      clearTimer();
    };
  }, []);

  const sendMessage = () => {
    if (userInput.trim() && conversation.status === 'connected') {
      conversation.sendUserMessage(userInput);
      setUserInput('');
    }
  };

  const daysUntilReturn = Math.max(
    0,
    Math.ceil((VACATION_END - new Date()) / (1000 * 60 * 60 * 24))
  );

  return (
    <div className="agent-container">

      <div className="vacation-banner">
        <div className="vacation-icon">🌴</div>
        <div className="vacation-info">
          <strong>Michael Otto ist im Urlaub</strong>
          <span>14. August – 7. September 2026</span>
          {isInVacation() && daysUntilReturn > 0 && (
            <span className="return-info">Rückkehr in {daysUntilReturn} Tagen · ab {RETURN_DATE}</span>
          )}
        </div>
        <div className="agent-badge">
          <span>Susi</span>
          <span className="agent-badge-sub">Urlaubsvertretung</span>
        </div>
      </div>

      {!isOnline && (
        <div className="network-warning offline" role="alert">
          Keine Internetverbindung – Gespräch pausiert, Wiederverbindung erfolgt automatisch, sobald das WLAN wieder da ist.
        </div>
      )}
      {isOnline && weakNetwork && (
        <div className="network-warning weak" role="status">
          Schwaches WLAN erkannt – Sprachqualität kann leiden.
        </div>
      )}

      <div className="conversation-box">
        <div className="messages">
          {messages.length === 0 && (
            <div className="empty-state">
              Gespräch starten, um Anrufe entgegenzunehmen
            </div>
          )}
          {messages.map((msg, idx) => (
            <div key={idx} className={`message ${msg.type}`}>
              <span className="badge">
                {msg.type === 'user' ? 'Anrufer' :
                 msg.type === 'agent' ? 'Susi' :
                 msg.type === 'error' ? 'Fehler' : 'System'}
              </span>
              <p>{msg.text}</p>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>
      </div>

      <div className="controls">
        <div className="status">
          <div className="status-row">
            <span>Status:</span>
            <strong className={`status-value ${reconnect && conversation.status !== 'connected' ? 'reconnecting' : conversation.status}`}>
              {reconnect && conversation.status !== 'connected'
                ? `Verbindung wird wiederhergestellt (${reconnect.attempt}/${MAX_RECONNECT_ATTEMPTS})…`
                : conversation.status === 'connected' ? 'Verbunden' :
                  conversation.status === 'connecting' ? 'Verbindet…' :
                  conversation.status === 'error' ? 'Fehler' : 'Getrennt'}
            </strong>
          </div>
          {(conversation.status === 'connected' || conversation.status === 'connecting' || reconnect) && (
            <div className="status-row">
              <span>Übertragung:</span>
              <strong className={transport === 'websocket' ? 'transport-fallback' : ''}>
                {TRANSPORT_LABEL[transport]}
              </strong>
            </div>
          )}
          {conversation.status === 'connected' && (
            <div className="status-row">
              <span>Susi:</span>
              <strong>{conversation.isSpeaking ? '🔊 Spricht' : '👂 Hört zu'}</strong>
            </div>
          )}
        </div>

        <div className="button-group">
          <button
            onClick={startConversation}
            disabled={conversation.status === 'connected' || conversation.status === 'connecting' || reconnect !== null}
            className="btn btn-primary"
          >
            Gespräch starten
          </button>
          <button
            onClick={endConversation}
            disabled={conversation.status !== 'connected' && reconnect === null}
            className="btn btn-danger"
          >
            Gespräch beenden
          </button>
        </div>

        {conversation.status === 'connected' && (
          <div className="input-group">
            <input
              type="text"
              value={userInput}
              onChange={(e) => setUserInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
              placeholder="Testnachricht eingeben…"
            />
            <button onClick={sendMessage} className="btn btn-secondary">
              Senden
            </button>
          </div>
        )}
      </div>

      {bookedAppointments.length > 0 && (
        <div className="appointments-box">
          <h3>Gebuchte Rückruftermine</h3>
          {bookedAppointments.map((apt, idx) => (
            <div key={idx} className="appointment-item">
              <strong>{apt.name}</strong>
              <span>{apt.datetime}</span>
              {apt.concern && <span className="concern">{apt.concern}</span>}
              <span className="timestamp">Gebucht: {apt.timestamp}</span>
            </div>
          ))}
        </div>
      )}

    </div>
  );
}

// useConversation benötigt ab @elevenlabs/react 1.x einen ConversationProvider
function SusiAgent() {
  return (
    <ConversationProvider>
      <SusiAgentInner />
    </ConversationProvider>
  );
}

export default SusiAgent;
