import { REPOSITORY } from "../app/Layout";
import { External, TextLink } from "../components/Links";

export default function Legal() {
  return (
    <div className="wrap page legal">
      <h1>Mentions légales</h1>
      <section>
        <h2>Éditeur</h2>
        <p>
          CADRAN est un site personnel et non professionnel, publié par Antonin
          CAVORY--DUPUIS, également responsable de la publication. Pour toute
          question ou correction :{" "}
          <External href={`${REPOSITORY}/issues`}>
            formulaire du dépôt GitHub
          </External>
          .
        </p>
      </section>
      <section>
        <h2>Hébergeur</h2>
        <p>
          GitHub, Inc., 88 Colin P. Kelly Jr. St., San Francisco, CA 94107,
          États-Unis.{" "}
          <External href="https://support.github.com/contact">
            Contacter GitHub
          </External>
        </p>
      </section>
      <section>
        <h2>Données personnelles</h2>
        <p>
          Le site ne demande aucune information, ne dépose aucun cookie et ne
          mesure pas l’audience. Les polices et les données viennent du même
          serveur que les pages. L’hébergeur traite l’adresse IP des visiteurs
          pour des raisons de sécurité, selon sa{" "}
          <External href="https://docs.github.com/fr/site-policy/privacy-policies/github-general-privacy-statement">
            déclaration de confidentialité
          </External>
          .
        </p>
        <p>
          Deux préférences restent dans votre navigateur et ne sont jamais
          envoyées : les montres du comparateur, effacées à la fermeture de
          l’onglet, et le raccourci de recherche.
        </p>
      </section>
      <section>
        <h2>Droits</h2>
        <p>
          Le code est sous licence MIT. Les données restent soumises aux
          licences de leurs sources, nommées à côté de chaque valeur. Les noms
          de marques et de modèles appartiennent à leurs propriétaires : ils
          servent ici à identifier des produits. Le site ne montre aucune
          photographie de montre, faute de droits établis.
        </p>
        <p>
          Les polices Source Serif 4, IBM Plex Sans et IBM Plex Mono sont sous
          SIL Open Font License 1.1.{" "}
          <a href={`${import.meta.env.BASE_URL}LICENCES.txt`}>
            Licences des composants
          </a>
        </p>
      </section>
      <TextLink to="/methodologie">Méthodologie et sources</TextLink>
    </div>
  );
}
