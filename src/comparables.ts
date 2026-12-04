import datos from './plan-guides/comparables.json'
import type { Exercise } from './db'
import { norm } from './lib'

const porGuia: Record<string, Record<string, string[]>> = datos

/** Solo alternativas explícitas del ejercicio; nunca se infieren por grupo muscular. */
export function comparablesPara(ejercicio: Exercise, guiaId?: string): string[] {
  const claves = new Set([ejercicio.nombre, ejercicio.slug, ...(ejercicio.alias ?? [])].map(norm))
  const listas = guiaId ? [porGuia[guiaId] ?? {}] : Object.values(porGuia)
  const encontrados = new Map<string, string>()
  for (const lista of listas) {
    for (const [nombre, alternativas] of Object.entries(lista)) {
      if (!claves.has(norm(nombre))) continue
      for (const alternativa of alternativas) {
        const clave = norm(alternativa)
        if (!claves.has(clave)) encontrados.set(clave, alternativa)
      }
    }
  }
  return [...encontrados.values()]
}
