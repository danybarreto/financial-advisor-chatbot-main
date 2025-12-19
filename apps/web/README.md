# Financial Advisor Web Frontend

Frontend moderno construido con Next.js 14, React, TypeScript y TailwindCSS.

## Características

- ✅ **Next.js 14** con App Router
- ✅ **TypeScript** para type-safety
- ✅ **TailwindCSS** para estilos modernos
- ✅ **Zustand** para gestión de estado
- ✅ **Axios** para peticiones HTTP
- ✅ **React Markdown** para renderizar mensajes
- ✅ **Lucide Icons** para iconos modernos

## Desarrollo Local

```bash
# Instalar dependencias
npm install

# Ejecutar en modo desarrollo
npm run dev

# Construir para producción
npm run build

# Ejecutar en producción
npm start
```

## Estructura del Proyecto

```
src/
├── app/              # Páginas (Next.js App Router)
├── components/       # Componentes reutilizables
├── lib/             # Utilidades y API
└── store/           # Gestión de estado (Zustand)
```

## Variables de Entorno

Crear un archivo `.env.local`:

```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Docker

```bash
# Construir imagen
docker build -t financial-advisor-web .

# Ejecutar contenedor
docker run -p 3000:3000 financial-advisor-web
```

