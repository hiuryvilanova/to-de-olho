import "./globals.css";

import type { Metadata, Viewport } from "next";

import { Plus_Jakarta_Sans } from "next/font/google";



import { AuthProvider } from "@/components/AuthProvider";
import { PwaRegister } from "@/components/PwaRegister";



const jakarta = Plus_Jakarta_Sans({

  subsets: ["latin"],

  variable: "--font-jakarta",

  display: "swap",

});



export const metadata: Metadata = {

  title: "Tô de Olho",

  description: "Inteligência reputacional pública",

  manifest: "/manifest.json",

  appleWebApp: {

    capable: true,

    title: "Tô de Olho",

  },

};



export const viewport: Viewport = {

  themeColor: "#2563eb",

};



export default function RootLayout({

  children,

}: Readonly<{

  children: React.ReactNode;

}>) {

  return (

    <html lang="pt-BR">

      <body className={jakarta.variable}>
        <AuthProvider>
          <PwaRegister />
          {children}
        </AuthProvider>
      </body>

    </html>

  );

}

