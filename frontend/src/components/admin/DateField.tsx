export function DateField({ label, name, value, required = false }: { label: string; name: string; value?: string | null; required?: boolean }): React.JSX.Element {
  return <label>{label}<input name={name} type="date" defaultValue={value ?? ''} required={required} /></label>;
}
