type LoadingScreenProps = {
  label?: string;
};

export function LoadingScreen({ label = "Carregando..." }: LoadingScreenProps) {
  return (
    <main className="loadingScreen">
      <div className="loadingCard">
        <div className="spinner" aria-hidden />
        <p>{label}</p>
      </div>
    </main>
  );
}
