import Foundation
import Vision
import ImageIO
// JSON {ruta: [[x, y, ancho, alto], …]} con TODAS las caras de cada imagen, de 0 a 1 y con y desde arriba. Lo usa encuadrar_fotos.py.
// (caras.swift es otro: una línea por imagen con exactamente una cara.)
var salida: [String: [[Double]]] = [:]
for ruta in CommandLine.arguments.dropFirst() {
  guard let f = CGImageSourceCreateWithURL(URL(fileURLWithPath: ruta) as CFURL, nil), let img = CGImageSourceCreateImageAtIndex(f, 0, nil) else { continue }
  let r = VNDetectFaceRectanglesRequest()
  try? VNImageRequestHandler(cgImage: img).perform([r])
  salida[ruta] = (r.results ?? []).map { let b = $0.boundingBox; return [Double(b.minX), Double(1 - b.maxY), Double(b.width), Double(b.height)] }
}
print(String(data: try! JSONSerialization.data(withJSONObject: salida), encoding: .utf8)!)
