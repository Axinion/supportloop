import { Mic } from "lucide-react";
import type { Capabilities } from "../api";
import type { useVoice } from "../use-voice";
import { Button } from "./ui/button";

function SignalWave({ values, label }: { values: number[]; label: string }) {
  const padded = [...Array(Math.max(0, 60 - values.length)).fill(0), ...values];
  const points = padded
    .map((v, i) => `${(i * 240) / 59},${30 - Math.min(1, v / 0.3) * 27}`)
    .join(" ");
  return (
    <svg
      className="signal-wave"
      viewBox="0 0 240 60"
      role="img"
      aria-label={label}
    >
      <line x1="0" y1="30" x2="240" y2="30" stroke="#d4d2e2" />
      <polyline
        points={points}
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
      />
    </svg>
  );
}

export function VoicePanel({
  voice,
  disabled,
  capabilities,
  onCorrect,
}: {
  voice: ReturnType<typeof useVoice>;
  disabled: boolean;
  capabilities: Capabilities | null;
  onCorrect: (text: string) => void;
}) {
  return (
    <section className="voice-panel" aria-label="Live voice conversation">
      <div className={voice.active ? "voice-orb active" : "voice-orb"}>
        <Mic size={30} />
      </div>
      <h2 role="status" aria-atomic="true">
        {voice.status}
      </h2>
      <p>
        Use fictional details and headphones. Each voice connection lasts up to
        one minute. Voice focuses on verified LoopDesk support. Repeat an
        unmatched phrase or use chat for general questions.
      </p>
      <div className="voice-meters">
        <label>
          Microphone{" "}
          <meter
            aria-label="Microphone signal"
            min={0}
            max={0.3}
            value={voice.input}
          />
        </label>
        <label>
          Playback{" "}
          <meter
            aria-label="Playback signal"
            min={0}
            max={0.3}
            value={voice.output}
          />
        </label>
      </div>
      <div className="voice-waves">
        <div>
          <span>Microphone amplitude history</span>
          <SignalWave
            values={voice.inputWave}
            label="Microphone RMS waveform"
          />
        </div>
        <div>
          <span>Playback amplitude history</span>
          <SignalWave values={voice.outputWave} label="Playback RMS waveform" />
        </div>
      </div>
      <div className="voice-actions">
        {!voice.active ? (
          <Button
            disabled={disabled || !capabilities?.voice}
            onClick={() => void voice.start()}
          >
            Start microphone
          </Button>
        ) : (
          <>
            <Button variant="outline" onClick={voice.interrupt}>
              Stop response
            </Button>
            <Button variant="outline" onClick={voice.stop}>
              End voice
            </Button>
          </>
        )}
        {!voice.active && capabilities?.failure_controls && (
          <Button
            variant="outline"
            disabled={disabled || !capabilities.voice}
            onClick={() => void voice.start(true)}
          >
            Test with synthetic speech
          </Button>
        )}
      </div>
      {!capabilities?.voice && (
        <p>
          Offline speech assets or synthesis are unavailable on this server.
          Return to chat.
        </p>
      )}
      <p className="voice-partial" aria-live="polite">
        {voice.partial ||
          (voice.active ? "Waiting for speech…" : "Microphone is off")}
      </p>
      {voice.final && (
        <>
          <p>Last recognized: {voice.final}</p>
          <Button
            variant="outline"
            onClick={() => onCorrect(voice.final)}
            disabled={disabled}
          >
            Correct in chat
          </Button>
        </>
      )}
      {!!voice.steps.length && (
        <details>
          <summary>Voice tool steps</summary>
          {voice.steps.map((step, i) => (
            <p key={i}>{step}</p>
          ))}
        </details>
      )}
      {voice.firstAudioMs !== null && (
        <p>
          Speech request to first scheduled audio:{" "}
          {Math.round(voice.firstAudioMs)} ms
        </p>
      )}
      {voice.stopMs !== null && (
        <p>Local playback queue cleared in {voice.stopMs.toFixed(1)} ms</p>
      )}
      {voice.error && <p role="alert">{voice.error}</p>}
    </section>
  );
}
