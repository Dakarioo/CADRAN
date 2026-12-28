import { TextLink } from "../components/Links";

export default function Missing() {
  return (
    <div className="wrap page">
      <p className="kicker">Erreur 404</p>
      <h1>Page introuvable</h1>
      <p className="intro">
        L’adresse est peut-être incomplète, ou la référence a quitté le
        catalogue.
      </p>
      <div className="actions">
        <TextLink to="/explorer" primary>
          Chercher une montre
        </TextLink>
        <TextLink to="/">Retour à l’accueil</TextLink>
      </div>
    </div>
  );
}
