import Foundation
import Vision
import ImageIO
// Una línea por imagen con exactamente UNA cara: ruta, centro x, centro y (desde arriba), alto de cara, ancho y alto de la imagen.
for ruta in CommandLine.arguments.dropFirst() {
  guard let f = CGImageSourceCreateWithURL(URL(fileURLWithPath: ruta) as CFURL, nil), let img = CGImageSourceCreateImageAtIndex(f, 0, nil) else { continue }
  let r = VNDetectFaceRectanglesRequest()
  try? VNImageRequestHandler(cgImage: img).perform([r])
  guard let c = r.results, c.count == 1 else { continue }
  let b = c[0].boundingBox, w = Double(img.width), h = Double(img.height)
  print("\(ruta)\t\(Int(b.midX * w))\t\(Int((1 - b.midY) * h))\t\(Int(b.height * h))\t\(img.width)\t\(img.height)")
}
