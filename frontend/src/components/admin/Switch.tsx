export function Switch({ label, name, checked = true }: { label: string; name: string; checked?: boolean }): React.JSX.Element {
  return <label className="admin-switch"><input type="checkbox" name={name} defaultChecked={checked} /><span>{label}</span></label>;
}
