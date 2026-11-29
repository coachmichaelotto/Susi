# Susi - ElevenLabs Conversational AI Agent

Susi Bestandskunden is a conversational AI agent powered by ElevenLabs.

**Agent ID:** `agent_6001kmswk8etf5rrfknb32hamt1k`

## Integration Methods

This repository contains implementations for multiple integration approaches:

1. **React SDK** - Web applications with WebRTC support
2. **React Native SDK** - Mobile applications
3. **Embeddable Widget** - Drop-in HTML component
4. **Python SDK** - Backend and CLI applications
5. **Direct WebSocket** - Custom implementations
6. **WebRTC** - Low-latency production deployments

## Quick Start

### React Web Integration

```bash
npm install
npm run dev
```

### Environment Setup

Create a `.env` file with your ElevenLabs API key:

```
VITE_ELEVENLABS_API_KEY=your_api_key_here
VITE_AGENT_ID=agent_6001kmswk8etf5rrfknb32hamt1k
```

## Documentation

- [Full Documentation](https://elevenlabs.io/docs/eleven-agents)
- [API Reference](https://elevenlabs.io/docs/api-reference/introduction)
- [Agents API](https://elevenlabs.io/docs/api-reference/agents/get)
- [Conversations API](https://elevenlabs.io/docs/api-reference/conversations/get)

## Bei schlechtem WLAN

Die App verbindet sich bei Abbrüchen automatisch neu (bis zu 5 Versuche mit wachsendem Abstand) und wechselt bei instabilem WebRTC auf WebSocket. Zusätzlich helfen diese Tipps:

- **Näher an den Router:** Weniger Wände und Abstand zwischen Gerät und Router verbessern die Verbindung deutlich.
- **5 GHz vs. 2,4 GHz:** 5 GHz ist schneller und weniger überlastet, hat aber geringere Reichweite. Bei größerer Entfernung ist 2,4 GHz oft stabiler.
- **LAN-Kabel:** Wenn möglich, das Gerät per Kabel direkt mit dem Router verbinden.
- **Mobiler Hotspot:** Als Ausweichlösung das Smartphone als Hotspot nutzen.
- **Bandbreitenfresser schließen:** Streaming, Downloads, Cloud-Sync und Videocalls auf anderen Geräten pausieren.
- **Router neu starten:** Strom für ca. 30 Sekunden trennen, dann neu starten.

## Project Structure

```
.
├── src/
│   ├── components/
│   │   └── SusiAgent.jsx
│   ├── App.jsx
│   └── main.jsx
├── public/
├── package.json
├── vite.config.js
└── README.md
```

## License

MIT
