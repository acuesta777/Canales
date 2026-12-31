import Foundation
import Vision
import ImageIO
// caras: por cada imagen, una línea «ruta<TAB>x,y,w,h;…» con las caras (proporción 0-1, origen arriba a la izquierda)
let rutas = Array(CommandLine.arguments.dropFirst())
var salida = [String](repeating: "", count: rutas.count)
let candado = NSLock()
DispatchQueue.concurrentPerform(iterations: rutas.count) { i in
    autoreleasepool {
        var t = ""
        if let f = CGImageSourceCreateWithURL(URL(fileURLWithPath: rutas[i]) as CFURL, nil), let img = CGImageSourceCreateImageAtIndex(f, 0, nil) {
            let r = VNDetectFaceRectanglesRequest()
            try? VNImageRequestHandler(cgImage: img, options: [:]).perform([r])
            t = (r.results ?? []).map { let b = $0.boundingBox; return String(format: "%.4f,%.4f,%.4f,%.4f", b.minX, 1 - b.maxY, b.width, b.height) }.joined(separator: ";")
        }
        candado.lock(); salida[i] = t; candado.unlock()
    }
}
for (i, r) in rutas.enumerated() { print("\(r)\t\(salida[i])") }
