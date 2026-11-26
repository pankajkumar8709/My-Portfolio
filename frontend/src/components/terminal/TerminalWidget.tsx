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

/* ── command responses ── */
function buildResponses(profile: Profile | undefined, projects: Project[]): Record<string, TermLine[]> {
  const name     = profile?.full_name ?? 'Pankaj Kumar Mahto';
  const role     = profile?.headline ?? 'AI & Backend Engineer';
  const location = profile?.location ?? '';
  const featured = projects.filter((p) => p.is_featured).slice(0, 4);

  return {
    whoami: [
      outputLine(`  ${name}`),
      outputLine(`  ${role}`),
      outputLine(`  ${location}`),
      blankLine(),
      outputLine('  focus   →  LLMs · RAG Systems · FastAPI · MLOps'),
      outputLine('  stack   →  Python · PyTorch · LangChain · PostgreSQL'),
    ],
    'ls projects/': featured.length
      ? [
          outputLine('  total ' + featured.length),
          ...featured.map((p) => outputLine(`  drwxr-xr-x  ${p.slug}/`)),
        ]
      : [outputLine('  (no featured projects yet)')],
    'cat status.txt': [
      outputLine('  ● open_to_work = True'),
      outputLine('  ● available    = True'),
      outputLine('  ● response_time ≈ 24h'),
    ],
    'git log --oneline': [
      outputLine('  a1f2c3d  feat: production RAG pipeline'),
      outputLine('  b4e5f6a  feat: LLM API gateway with rate limiting'),
      outputLine('  c7d8e9b  fix: async FastAPI endpoint optimization'),
      outputLine('  d1e2f3c  feat: MLOps CI/CD pipeline'),
    ],
    help: [
      outputLine('  available commands:'),
      blankLine(),
      outputLine('  whoami           —  identity'),
      outputLine('  ls projects/     —  featured work'),
      outputLine('  cat status.txt   —  availability'),
      outputLine('  git log --oneline —  recent commits'),
      outputLine('  clear            —  reset terminal'),
    ],
    clear: [],
  };
}

/* ── boot sequence lines (typed automatically) ── */
const BOOT: Array<{ delay: number; line: TermLine }> = [
  { delay: 300,  line: promptLine('whoami') },
  { delay: 900,  line: outputLine('  Pankaj Kumar Mahto') },
  { delay: 1050, line: outputLine('  AI & Backend Engineer') },
  { delay: 1200, line: blankLine() },
  { delay: 1400, line: promptLine('cat status.txt') },
  { delay: 1900, line: outputLine('  ● open_to_work = True') },
  { delay: 2100, line: blankLine() },
  { delay: 2300, line: promptLine('ls projects/ --featured') },
];

/* ── component ── */
interface Props {
  profile:  Profile | undefined;
  projects: Project[];
}

export function TerminalWidget({ profile, projects }: Props): React.JSX.Element {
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

  /* boot sequence */
  useEffect(() => {
    const timers: ReturnType<typeof setTimeout>[] = [];

    BOOT.forEach(({ delay, line }) => {
      timers.push(
        setTimeout(() => setLines((prev) => [...prev, line]), delay),
      );
    });

    /* after boot, add featured project names */
    const featuredDelay = 2800;
    const featured = projects.filter((p) => p.is_featured).slice(0, 4);
    if (featured.length) {
      featured.forEach((p, i) => {
        timers.push(
          setTimeout(
            () => setLines((prev) => [...prev, outputLine(`  drwxr-xr-x  ${p.slug}/`)]),
            featuredDelay + i * 120,
          ),
        );
      });
    } else {
      timers.push(
        setTimeout(
          () => setLines((prev) => [...prev, outputLine('  (no featured projects yet)')]),
          featuredDelay,
        ),
      );
    }

    const doneDelay = featuredDelay + featured.length * 120 + 300;
    timers.push(
      setTimeout(() => {
        setLines((prev) => [...prev, blankLine()]);
        setBooting(false);
      }, doneDelay),
    );

    return () => timers.forEach(clearTimeout);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projects.length]);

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
