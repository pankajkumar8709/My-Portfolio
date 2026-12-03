import { useEffect, useRef, useState, useCallback } from 'react';
import type { Profile, Project } from '../../api/types';

/* ── types ── */
interface TermLine {
  kind: 'prompt' | 'output' | 'blank' | 'error';
  content: string;
}

/* ── helpers ── */
function promptLine(cmd: string): TermLine {
  return { kind: 'prompt', content: cmd };
}
function outputLine(text: string): TermLine {
  return { kind: 'output', content: text };
}
function blankLine(): TermLine {
  return { kind: 'blank', content: '' };
}
function errorLine(text: string): TermLine {
  return { kind: 'error', content: text };
}

/* command responses: everything comes from the profile and projects, nothing is invented */
function buildResponses(profile: Profile | undefined, projects: Project[]): Record<string, TermLine[]> {
  const featured = projects.filter((p) => p.is_featured).slice(0, 4);
  const titles = profile?.typed_titles.filter(Boolean) ?? [];

  return {
    whoami: [
      outputLine(`  ${profile?.full_name ?? ''}`),
      outputLine(`  ${profile?.headline ?? ''}`),
      ...(profile?.location ? [outputLine(`  ${profile.location}`)] : []),
      ...(titles.length ? [blankLine(), outputLine(`  focus     ${titles.join(' · ')}`)] : []),
    ],
    'ls projects/': featured.length
      ? [outputLine('  total ' + featured.length), ...featured.map((p) => outputLine(`  drwxr-xr-x  ${p.slug}/`))]
      : [outputLine('  (no featured projects yet)')],
    'cat status.txt': [statusLine(profile)],
    help: [
      outputLine('  available commands:'),
      blankLine(),
      outputLine('  whoami           -  identity'),
      outputLine('  ls projects/     -  featured work'),
      outputLine('  cat status.txt   -  availability'),
      outputLine('  clear            -  reset terminal'),
    ],
    clear: [],
  };
}

function statusLine(profile: Profile | undefined): TermLine {
  return outputLine(`  ● open_to_work = ${profile?.open_to_work ? 'True' : 'False'}`);
}

/* boot sequence, typed automatically once the profile and projects have loaded */
function bootLines(profile: Profile, featured: Project[]): Array<{ delay: number; line: TermLine }> {
  const steps: Array<{ delay: number; line: TermLine }> = [
    { delay: 300, line: promptLine('whoami') },
    { delay: 900, line: outputLine(`  ${profile.full_name}`) },
    { delay: 1050, line: outputLine(`  ${profile.headline}`) },
    { delay: 1200, line: blankLine() },
    { delay: 1400, line: promptLine('cat status.txt') },
    { delay: 1900, line: statusLine(profile) },
    { delay: 2100, line: blankLine() },
    { delay: 2300, line: promptLine('ls projects/ --featured') },
  ];
  const listed = featured.length ? featured.map((p) => outputLine(`  drwxr-xr-x  ${p.slug}/`)) : [outputLine('  (no featured projects yet)')];
  listed.forEach((line, i) => steps.push({ delay: 2800 + i * 120, line }));
  return steps;
}

/* ── component ── */interface Props {
  profile:  Profile | undefined;
  projects: Project[];
  /** True once the profile and projects requests have both finished. */
  ready:    boolean;
}

export function TerminalWidget({ profile, projects, ready }: Props): React.JSX.Element {
  const [lines,   setLines]   = useState<TermLine[]>([]);
  const [input,   setInput]   = useState('');
  const [booting, setBooting] = useState(true);
  const bodyRef  = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const responses = buildResponses(profile, projects);

  /* scroll to bottom whenever lines change */
  useEffect(() => {
    const el = bodyRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [lines]);

  /* boot sequence: waits for data, and starts from an empty screen each time so lines never repeat */
  const featuredKey = projects.filter((p) => p.is_featured).map((p) => p.slug).join(',');
  useEffect(() => {
    if (!ready || !profile) return undefined;
    setLines([]);
    setBooting(true);
    const steps = bootLines(profile, projects.filter((p) => p.is_featured).slice(0, 4));
    const timers = steps.map(({ delay, line }) => setTimeout(() => setLines((prev) => [...prev, line]), delay));
    const done = (steps[steps.length - 1]?.delay ?? 0) + 300;
    timers.push(setTimeout(() => { setLines((prev) => [...prev, blankLine()]); setBooting(false); }, done));
    return () => timers.forEach(clearTimeout);
    // Restart only when the content that is typed out changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, profile?.full_name, profile?.headline, profile?.open_to_work, featuredKey]);

  /* run a command */
  const run = useCallback((raw: string) => {
    const cmd = raw.trim().toLowerCase();
    if (!cmd) return;

    if (cmd === 'clear') {
      setLines([]);
      return;
    }

    const result = responses[cmd];
    const append: TermLine[] = [promptLine(cmd)];

    if (result) {
      append.push(...result);
    } else {
      append.push(errorLine(`  bash: ${cmd}: command not found`));
      append.push(outputLine('  type "help" for available commands'));
    }

    append.push(blankLine());
    setLines((prev) => [...prev, ...append]);
  }, [responses]);

  const onKey = (e: React.KeyboardEvent<HTMLInputElement>): void => {
    if (e.key === 'Enter') {
      run(input);
      setInput('');
    }
  };

  return (
    <div className="terminal-window">
      {/* title bar */}
      <div className="terminal-titlebar">
        <span className="term-btn close" />
        <span className="term-btn min" />
        <span className="term-btn max" />
        <span className="terminal-title">pankaj@portfolio:~</span>
      </div>

      {/* output body */}
      <div className="terminal-body" ref={bodyRef}>
        {lines.map((line, i) => {
          if (line.kind === 'blank') return <div key={i} className="term-blank" />;
          if (line.kind === 'prompt') {
            return (
              <div key={i} className="term-line">
                <span className="term-host">pankaj</span>
                <span className="term-sep">@portfolio</span>
                <span className="term-sep">:</span>
                <span className="term-prompt">~</span>
                <span className="term-sep">$</span>
                <span className="term-cmd">&nbsp;{line.content}</span>
              </div>
            );
          }
          if (line.kind === 'error') {
            return <div key={i} className="term-line"><span className="term-err">{line.content}</span></div>;
          }
          return (
            <div key={i} className="term-line">
              <span className="term-out">{line.content}</span>
            </div>
          );
        })}

        {/* live cursor while booting */}
        {booting && <div className="term-line"><span className="term-cursor" /></div>}
      </div>

      {/* interactive input row (shown after boot) */}
      {!booting && (
        <div
          className="terminal-input-row"
          onClick={() => inputRef.current?.focus()}
        >
          <span className="term-host">pankaj</span>
          <span className="term-sep">@portfolio</span>
          <span className="term-sep">:</span>
          <span className="term-prompt">~</span>
          <span className="term-sep">$&nbsp;</span>
          <input
            ref={inputRef}
            className="terminal-input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKey}
            aria-label="Terminal input"
            autoComplete="off"
            autoCapitalize="off"
            spellCheck={false}
          />
          <span className="term-cursor" />
        </div>
      )}
    </div>
  );
}
