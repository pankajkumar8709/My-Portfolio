import { useState } from 'react';

export function TagInput({ label, name, initial = [] }: { label: string; name: string; initial?: string[] }): React.JSX.Element {
  const [values, setValues] = useState(initial);
  const [value, setValue] = useState('');
  const add = (): void => { const next = value.trim(); if (next && !values.includes(next)) setValues((items) => [...items, next]); setValue(''); };
  return <div className="tag-input"><label htmlFor={`${name}-entry`}>{label}</label><div className="tag-input-chips">{values.map((item) => <span className="chip" key={item}>{item}<button type="button" aria-label={`Remove ${item}`} onClick={() => setValues((items) => items.filter((entry) => entry !== item))}>×</button></span>)}</div><input id={`${name}-entry`} value={value} onChange={(event) => setValue(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') { event.preventDefault(); add(); } if (event.key === 'Backspace' && !value && values.length) setValues((items) => items.slice(0, -1)); }} placeholder="Type and press Enter" /><input type="hidden" name={name} value={JSON.stringify(values)} /></div>;
}
