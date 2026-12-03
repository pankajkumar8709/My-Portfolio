import { useState } from 'react';
import { api } from '../../api/client';
import { isPdf } from '../../lib/media';

interface Props {
  label: string;
  /** media accepts images and PDFs; image is for fields the site renders in an <img>. */
  kind: 'image' | 'media' | 'resume';
  /** Form field name submitted with the surrounding form. */
  name: string;
  initialPath?: string | null;
  onUploaded?: (path: string | null) => void;
}

const ACCEPT = { image: 'image/png,image/jpeg,image/webp', media: 'image/png,image/jpeg,image/webp,application/pdf', resume: 'application/pdf' } as const;
const HINT = { image: 'PNG, JPEG or WebP', media: 'PNG, JPEG, WebP or PDF', resume: 'PDF' } as const;

async function uploadFile(file: File, kind: 'image' | 'media' | 'resume'): Promise<string> {
  const form = new FormData();
  form.set('kind', kind);
  form.set('file', file);
  const response = await api.post<{ path: string }>('/admin/upload', form);
  return response.path;
}

export function ImageUpload({ label, kind, name, initialPath, onUploaded }: Props): React.JSX.Element {
  const [path, setPath] = useState(initialPath ?? '');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const upload = async (file: File): Promise<void> => {
    setError(null);
    setBusy(true);
    try {
      const uploaded = await uploadFile(file, kind);
      setPath(uploaded);
      onUploaded?.(uploaded);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Upload failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="image-upload">
      <label>
        {label}
        <input
          type="file"
          accept={ACCEPT[kind]}
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) void upload(file);
            event.target.value = '';
          }}
        />
      </label>
      <small>{HINT[kind]} · maximum 5 MB</small>
      {busy && <span>Uploading…</span>}
      {error && <span role="alert">{error}</span>}
      {path && (
        <div className="upload-preview">
          {isPdf(path)
            ? <a href={path} target="_blank" rel="noopener noreferrer">Current PDF</a>
            : <img src={path} alt={`${label} preview`} />}
          <button type="button" onClick={() => { setPath(''); onUploaded?.(null); }}>Remove</button>
        </div>
      )}
      <input type="hidden" name={name} value={path} />
    </div>
  );
}

/** Multiple images, submitted as one newline-separated field. */
export function MultiImageUpload({ label, name, initialPaths, allowPdf = false }: { label: string; name: string; initialPaths?: string[]; allowPdf?: boolean }): React.JSX.Element {
  const [paths, setPaths] = useState<string[]>(initialPaths ?? []);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const add = async (files: FileList): Promise<void> => {
    setError(null);
    setBusy(true);
    try {
      const uploaded: string[] = [];
      for (const file of Array.from(files)) uploaded.push(await uploadFile(file, allowPdf ? 'media' : 'image'));
      setPaths((current) => [...current, ...uploaded]);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Upload failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="image-upload">
      <label>
        {label}
        <input
          type="file"
          multiple
          accept={ACCEPT[allowPdf ? 'media' : 'image']}
          onChange={(event) => {
            if (event.target.files?.length) void add(event.target.files);
            event.target.value = '';
          }}
        />
      </label>
      <small>{HINT[allowPdf ? 'media' : 'image']} · maximum 5 MB each</small>
      {busy && <span>Uploading…</span>}
      {error && <span role="alert">{error}</span>}
      {paths.map((src) => (
        <div className="upload-preview" key={src}>
          {isPdf(src) ? <a href={src} target="_blank" rel="noopener noreferrer">PDF file</a> : <img src={src} alt="" />}
          <button type="button" onClick={() => setPaths((current) => current.filter((item) => item !== src))}>Remove</button>
        </div>
      ))}
      <input type="hidden" name={name} value={paths.join('\n')} />
    </div>
  );
}
