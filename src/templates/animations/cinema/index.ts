import { CanvasSceneContext, sanitizeSceneContext } from "../mathUtils";
import { makeCinemaInput } from "./cinemaPrimitives";
import { renderDogaSuWorld } from "./dogaSu";
import { renderKozmosWorld } from "./kozmos";
import { renderSiyerMekkeWorld } from "./siyerMekke";

export * from "./cinemaPrimitives";
export { SIYER_MEKKE_WORLD_IDS, renderSiyerMekkeWorld } from "./siyerMekke";
export { KOZMOS_WORLD_IDS, renderKozmosWorld } from "./kozmos";
export { DOGA_SU_WORLD_IDS, renderDogaSuWorld } from "./dogaSu";

/**
 * Modüler Sinema Yönlendiricisi (Faz 1 · Görev #4)
 * ------------------------------------------------
 * El emeği sinema dünyalarını (siyerMekke -> kozmos -> dogaSu) çalıştırır;
 * eşleşme yoksa eski 37k satırlık backgroundEngines.ts arşivine güvenli geri düşer.
 */
export function renderModularCinemaWorld(
  bgId: string,
  sc: CanvasSceneContext,
  colA?: string,
  colB?: string
): boolean {
  if (!bgId || !sc || !sc.ctx) return false;
  const input = makeCinemaInput(sanitizeSceneContext(sc), colA, colB);
  if (renderSiyerMekkeWorld(bgId, input)) return true;
  if (renderKozmosWorld(bgId, input)) return true;
  if (renderDogaSuWorld(bgId, input)) return true;
  return false;
}
