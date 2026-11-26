import ReactMarkdown from 'react-markdown';

export function MarkdownField({ label, name, value = '' }: { label: string; name: string; value?: string }): React.JSX.Element {
  return <div className="markdown-field"><label>{label}<textarea name={name} rows={8} defaultValue={value} /></label><div className="markdown-preview" aria-label="Markdown preview"><ReactMarkdown>{value}</ReactMarkdown></div></div>;
}
