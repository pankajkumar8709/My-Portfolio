export function SectionHeading({
  label,
  title,
  description,
  id,
}: {
  label:        string;
  title:        string;
  description?: string;
  id:           string;
}): React.JSX.Element {
  return (
    <div className="section-heading">
      <div className="section-label">{label}</div>
      <h2 id={id}>{title}</h2>
      {description && <p>{description}</p>}
    </div>
  );
}
