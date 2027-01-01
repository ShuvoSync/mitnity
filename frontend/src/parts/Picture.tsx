/** A 3D picture from design/pictures. Not for anything smaller than 80px. */
export function Picture({ name, className = "", lazy = false }: { name: string; className?: string; lazy?: boolean }) {
  return <img className={`m-pic ${className}`} src={`/pictures/${name}.webp`} alt="" loading={lazy ? "lazy" : undefined} />;
}
