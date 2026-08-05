"""Machine à états d'une candidature (§6).

Deux exigences y sont vérifiées :
  · aucune transition non prévue n'est possible ;
  · aucune transition n'est silencieuse — chacune laisse un événement horodaté.
"""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from job_agent.storage.models import (
    ETATS_TERMINAUX,
    SORTIES,
    Candidature,
    Evenement,
    StatutCandidature,
    TransitionInterdite,
    TypeEvenement,
    transitions_autorisees,
)

S = StatutCandidature


def test_statut_initial(candidature: Candidature) -> None:
    assert candidature.statut is S.DETECTEE
    assert not candidature.est_terminale


def test_chaine_nominale_complete(session: Session, candidature: Candidature) -> None:
    chaine = [S.A_VALIDER, S.PRETE, S.ENVOYEE, S.RELANCE_1, S.RELANCE_2, S.SANS_SUITE]
    for cible in chaine:
        candidature.changer_statut(cible)
    session.commit()

    assert candidature.statut is S.SANS_SUITE
    assert candidature.est_terminale
    assert [e.statut_apres for e in candidature.evenements] == chaine


def test_saut_dans_la_chaine_interdit(candidature: Candidature) -> None:
    with pytest.raises(TransitionInterdite, match="detectee → envoyee"):
        candidature.changer_statut(S.ENVOYEE)
    assert candidature.statut is S.DETECTEE, "l'état ne doit pas bouger en cas de refus"


def test_retour_en_arriere_interdit(candidature: Candidature) -> None:
    candidature.changer_statut(S.A_VALIDER)
    with pytest.raises(TransitionInterdite):
        candidature.changer_statut(S.DETECTEE)


@pytest.mark.parametrize("terminal", sorted(ETATS_TERMINAUX, key=lambda s: s.value))
def test_aucune_sortie_depuis_un_etat_terminal(terminal: StatutCandidature) -> None:
    assert transitions_autorisees(terminal) == frozenset()


def test_etat_terminal_bloque_toute_transition(candidature: Candidature) -> None:
    candidature.changer_statut(S.ANNULEE)
    assert candidature.est_terminale
    for cible in S:
        if cible is S.ANNULEE:
            continue
        with pytest.raises(TransitionInterdite):
            candidature.changer_statut(cible)


@pytest.mark.parametrize("sortie", sorted(SORTIES, key=lambda s: s.value))
def test_sorties_accessibles_depuis_un_etat_non_terminal(
    session: Session, offre, sortie: StatutCandidature
) -> None:
    """§6 : « avec sorties possibles à tout moment »."""
    c = Candidature(offre_id=offre.id)
    session.add(c)
    c.changer_statut(S.A_VALIDER)
    c.changer_statut(sortie)
    assert c.statut is sortie


def test_transition_vers_soi_meme_interdite(candidature: Candidature) -> None:
    with pytest.raises(TransitionInterdite):
        candidature.changer_statut(S.DETECTEE)


def test_reponse_positive_puis_entretien(candidature: Candidature) -> None:
    candidature.changer_statut(S.A_VALIDER)
    candidature.changer_statut(S.REPONSE_POSITIVE)
    candidature.changer_statut(S.ENTRETIEN)
    assert candidature.statut is S.ENTRETIEN


def test_chaque_transition_est_journalisee(session: Session, candidature: Candidature) -> None:
    candidature.changer_statut(S.A_VALIDER, motif="score 0.82 au-dessus du seuil")
    session.commit()

    evenements = session.query(Evenement).filter_by(candidature_id=candidature.id).all()
    assert len(evenements) == 1
    ev = evenements[0]
    assert ev.type is TypeEvenement.TRANSITION
    assert ev.statut_avant is S.DETECTEE
    assert ev.statut_apres is S.A_VALIDER
    assert ev.contenu == "score 0.82 au-dessus du seuil"
    assert ev.date is not None


def test_transition_refusee_ne_journalise_rien(session: Session, candidature: Candidature) -> None:
    with pytest.raises(TransitionInterdite):
        candidature.changer_statut(S.ENVOYEE)
    session.commit()
    assert session.query(Evenement).filter_by(candidature_id=candidature.id).count() == 0


def test_message_d_erreur_liste_les_transitions_possibles(candidature: Candidature) -> None:
    with pytest.raises(TransitionInterdite) as exc:
        candidature.changer_statut(S.RELANCE_1)
    message = str(exc.value)
    assert "a_valider" in message
    assert "annulee" in message


def test_horodatage_personnalise(session: Session, candidature: Candidature, hier) -> None:
    ev = candidature.changer_statut(S.A_VALIDER, horodatage=hier)
    session.commit()
    assert ev.date == hier
