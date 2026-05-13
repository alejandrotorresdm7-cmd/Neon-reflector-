from pygame import*
import random
import math



init()
font.init()
# mixer.init()
# Dimensiones de la ventana
ANCHO, ALTO = 1000, 700
# Dimensiones del Mapa (Mundo virtual)
MAPA_W, MAPA_H = 3000, 3000
FPS = 60

# Colores Neón
NEGRO = (10, 10, 15)
BLANCO = (255, 255, 255)
CYAN_NEON = (0, 255, 255)
MAGENTA_NEON = (255, 0, 255)
AMARILLO_NEON = (255, 255, 0)
ROJO_NEON = (255, 50, 50)
VERDE_NEON = (50, 255, 50)
NARANJA_NEON = (255, 165, 0)

# Rarezas
RARIDADES = {
    "Común": BLANCO,
    "Raro": CYAN_NEON,
    "Épico": MAGENTA_NEON,
    "Legendario": NARANJA_NEON
}

# Fuentes
fuente_hud = font.SysFont('Consolas', 18, bold=True)
fuente_titulo = font.SysFont('Consolas', 60, bold=True)


class Camara:
    """Gestiona el desplazamiento del mundo respecto al jugador."""
    def __init__(self, ancho, alto):
        self.rect = Rect(0, 0, ancho, alto)
        self.ancho = ancho
        self.alto = alto

    def aplicar(self, entidad):
        return entidad.rect.move(self.rect.topleft)

    def update(self, objetivo):
        x = -objetivo.rect.centerx + int(ANCHO / 2)
        y = -objetivo.rect.centery + int(ALTO / 2)
        # Limitar scroll al mapa
        x = min(0, max(-(self.ancho - ANCHO), x))
        y = min(0, max(-(self.alto - ALTO), y))
        self.rect = Rect(x, y, self.ancho, self.alto)


class Proyectil(sprite.Sprite):
    def __init__(self, x, y, angulo, speed, damage, color, es_jugador=False):
        super().__init__()
        self.image = Surface((10, 10), SRCALPHA)
        draw.circle(self.image, color, (5, 5), 5)
        self.rect = self.image.get_rect(center=(x, y))
        self.vel_x = math.cos(angulo) * speed
        self.vel_y = math.sin(angulo) * speed
        self.damage = damage
        self.es_jugador = es_jugador
        self.vida = 120 # frames de vida

    def update(self):
        self.rect.x += self.vel_x
        self.rect.y += self.vel_y
        self.vida -= 1
        if self.vida <= 0:
            self.kill()

class Granada(sprite.Sprite):
    def __init__(self, x, y, objetivo_x, objetivo_y, tipo):
        super().__init__()
        self.tipo = tipo # 'comun', 'flash', 'fusion'
        self.image = Surface((15, 15), SRCALPHA)
        color = BLANCO if tipo == 'comun' else (AMARILLO_NEON if tipo == 'flash' else MAGENTA_NEON)
        draw.circle(self.image, color, (7, 7), 7)
        self.rect = self.image.get_rect(center=(x, y))
        
        angulo = math.atan2(objetivo_y - y, objetivo_x - x)
        dist = min(math.hypot(objetivo_x - x, objetivo_y - y), 300)
        self.vel_x = math.cos(angulo) * (dist / 30)
        self.vel_y = math.sin(angulo) * (dist / 30)
        self.timer = 60 # 1 segundo para explotar

    def update(self):
        if self.timer > 0:
            self.rect.x += self.vel_x
            self.rect.y += self.vel_y
            self.vel_x *= 0.92 # Fricción aire
            self.vel_y *= 0.92
            self.timer -= 1
        return self.timer <= 0


class Arma:
    def __init__(self, nombre, tipo, damage, cadencia, velocidad_bala, movilidad, rareza):
        self.nombre = nombre
        self.tipo = tipo # SMG, AR, SHOTGUN
        self.damage = damage
        self.cadencia = cadencia # frames entre disparos
        self.v_bala = velocidad_bala
        self.movilidad = movilidad
        self.rareza = rareza
        self.municion_max = 30 if tipo == "AR" else (50 if tipo == "SMG" else 8)
        self.municion = self.municion_max
        self.ultimo_disparo = 0

def generar_arma_aleatoria():
    tipos = ["SMG", "AR", "SHOTGUN"]
    t = random.choice(tipos)
    rareza = random.choices(["Común", "Raro", "Épico", "Legendario"], weights=[60, 25, 10, 5])[0]
    mult = {"Común": 1, "Raro": 1.3, "Épico": 1.7, "Legendario": 2.5}[rareza]
    
    if t == "SMG":
        return Arma(f"Neon-S {random.randint(1,99)}", t, 5*mult, 5, 15, 1.2, rareza)
    elif t == "AR":
        return Arma(f"Pulse-R {random.randint(1,99)}", t, 12*mult, 15, 20, 1.0, rareza)
    else:
        return Arma(f"Core-Breaker {random.randint(1,99)}", t, 8*mult, 40, 12, 1.1, rareza)


class Jugador(sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = Surface((40, 40), SRCALPHA)
        draw.rect(self.image, CYAN_NEON, (0, 0, 40, 40), 3)
        self.rect = self.image.get_rect(center=(MAPA_W//2, MAPA_H//2))
        
        self.hp_max = 100
        self.hp = 100
        self.speed = 5
        
        # Sistema de Escudo
        self.escudo_max = 100
        self.escudo_actual = 100
        self.escudo_activo = False
        self.parry_window = 0
        
        # Inventario
        self.armas = [generar_arma_aleatoria()]
        self.arma_actual_idx = 0
        self.granadas = {"comun": 3, "flash": 2, "fusion": 1}
        
    def update(self):
        keys = key.get_pressed()
        arma = self.armas[self.arma_actual_idx]
        mod_vel = arma.movilidad
        
        # Movimiento
        if keys[K_a]: self.rect.x -= self.speed * mod_vel
        if keys[K_d]: self.rect.x += self.speed * mod_vel
        if keys[K_w]: self.rect.y -= self.speed * mod_vel
        if keys[K_s]: self.rect.y += self.speed * mod_vel
        
        # Limites mapa
        self.rect.clamp_ip(Rect(0, 0, MAPA_W, MAPA_H))
        
        # Gestión Escudo
        self.escudo_activo = mouse.get_pressed()[2] and self.escudo_actual > 0
        if self.escudo_activo:
            self.escudo_actual -= 0.5
        else:
            if self.escudo_actual < self.escudo_max:
                self.escudo_actual += 0.1 # Regeneración pasiva lenta
                
        # Regeneración pasiva HP
        if self.hp < self.hp_max:
            self.hp += 0.01


class Enemigo(sprite.Sprite):
    def __init__(self, x, y, tipo, nivel):
        super().__init__()
        self.tipo = tipo
        self.nivel = nivel
        self.image = Surface((40, 40), SRCALPHA)
        self.color = ROJO_NEON if tipo == "perseguidor" else (AMARILLO_NEON if tipo == "segador" else MAGENTA_NEON)
        draw.polygon(self.image, self.color, [(20,0), (40,40), (0,40)])
        self.rect = self.image.get_rect(center=(x, y))
        
        self.hp = 30 + (nivel * 10)
        self.speed = (3 + nivel*0.2) if tipo != "segador" else (6 + nivel*0.3)
        self.timer_ataque = 0
        self.aturdido = 0

    def update(self, player, balas_enemigas):
        if self.aturdido > 0:
            self.aturdido -= 1
            return

        dist = math.hypot(player.rect.centerx - self.rect.centerx, player.rect.centery - self.rect.centery)
        angulo = math.atan2(player.rect.centery - self.rect.centery, player.rect.centerx - self.rect.centerx)

        if self.tipo == "perseguidor":
            self.rect.x += math.cos(angulo) * self.speed
            self.rect.y += math.sin(angulo) * self.speed
        
        elif self.tipo == "tirador":
            if dist > 400:
                self.rect.x += math.cos(angulo) * self.speed
                self.rect.y += math.sin(angulo) * self.speed
            
            self.timer_ataque -= 1
            if self.timer_ataque <= 0:
                # Rafaga de proyectiles
                for i in range(3):
                    b = Proyectil(self.rect.centerx, self.rect.centery, angulo, 10 + self.nivel, 5, self.color)
                    balas_enemigas.add(b)
                self.timer_ataque = random.choice([60, 120, 180, 30])

        elif self.tipo == "segador":
            # Movimiento errático rápido para entorpecer
            self.rect.x += math.cos(angulo + math.sin(time.get_ticks()*0.01)) * self.speed
            self.rect.y += math.sin(angulo + math.sin(time.get_ticks()*0.01)) * self.speed


class Item(sprite.Sprite):
    def __init__(self, x, y, tipo):
        super().__init__()
        self.tipo = tipo # 'hp', 'ammo', 'shield', 'weapon'
        self.image = Surface((20, 20), SRCALPHA)
        color = VERDE_NEON if tipo=='hp' else (BLANCO if tipo=='ammo' else CYAN_NEON)
        draw.rect(self.image, color, (0, 0, 20, 20), 2)
        self.rect = self.image.get_rect(center=(x, y))


class NeonReflector:
    def __init__(self):
        self.screen = display.set_mode((ANCHO, ALTO))
        display.set_caption("NEON REFLECTOR: ARCADIA")
        self.reloj = time.Clock()
        self.estado = "MENU"
        self.reset_game()

    def reset_game(self):
        self.player = Jugador()
        self.camara = Camara(MAPA_W, MAPA_H)
        self.enemigos = sprite.Group()
        self.balas_player = sprite.Group()
        self.balas_enemigas = sprite.Group()
        self.items = sprite.Group()
        self.granadas_activas = sprite.Group()
        self.nivel = 1
        self.score = 0
        self.frames_nivel = 0
        
        # Generar items iniciales
        for _ in range(30):
            it = Item(random.randint(0, MAPA_W), random.randint(0, MAPA_H), random.choice(['hp', 'ammo', 'shield']))
            self.items.add(it)

    def spawn_wave(self):
        for _ in range(3 + self.nivel):
            tipo = random.choice(["tirador", "perseguidor", "segador"])
            # Spawn fuera de la vista del jugador
            x = self.player.rect.x + random.choice([-600, 600])
            y = self.player.rect.y + random.choice([-600, 600])
            self.enemigos.add(Enemigo(x, y, tipo, self.nivel))

    def handle_input(self):
        for e in event.get():
            if e.type == QUIT: return False
            if self.estado == "MENU" and e.type == KEYDOWN:
                self.estado = "JUEGO"
            if self.estado == "GAMEOVER" and e.type == KEYDOWN and e.key == K_r:
                self.reset_game()
                self.estado = "JUEGO"
            
            if self.estado == "JUEGO":
                if e.type == MOUSEBUTTONDOWN:
                    if e.button == 1: # Disparo
                        self.shoot()
                    if e.button == 3: # El escudo se maneja en el update continuo
                        pass
                if e.type == KEYDOWN:
                    if e.key == K_q: # Cambio arma
                        self.player.arma_actual_idx = (self.player.arma_actual_idx + 1) % len(self.player.armas)
                    if e.key == K_e: # Granada
                        self.lanzar_granada()
        return True

    def shoot(self):
        arma = self.player.armas[self.player.arma_actual_idx]
        if arma.municion > 0:
            mx, my = mouse.get_pos()
            # Ajustar coordenadas mouse a coordenadas mundo
            mundo_x = mx - self.camara.rect.x
            mundo_y = my - self.camara.rect.y
            angulo = math.atan2(mundo_y - self.player.rect.centery, mundo_x - self.player.rect.centerx)
            
            if arma.tipo == "SHOTGUN":
                for a in [-0.2, -0.1, 0, 0.1, 0.2]:
                    b = Proyectil(self.player.rect.centerx, self.player.rect.centery, angulo + a, arma.v_bala, arma.damage, VERDE_NEON, True)
                    self.balas_player.add(b)
            else:
                b = Proyectil(self.player.rect.centerx, self.player.rect.centery, angulo, arma.v_bala, arma.damage, VERDE_NEON, True)
                self.balas_player.add(b)
            
            arma.municion -= 1

    def lanzar_granada(self):
        # Lógica simplificada: usa granada común si hay
        if self.player.granadas["comun"] > 0:
            mx, my = mouse.get_pos()
            mundo_x = mx - self.camara.rect.x
            mundo_y = my - self.camara.rect.y
            g = Granada(self.player.rect.centerx, self.player.rect.centery, mundo_x, mundo_y, 'comun')
            self.granadas_activas.add(g)
            self.player.granadas["comun"] -= 1

    def logic(self):
        if self.estado != "JUEGO": return

        self.player.update()
        self.camara.update(self.player)
        
        # Dificultad progresiva
        self.frames_nivel += 1
        if self.frames_nivel % 600 == 0: # Cada 10 segundos
            self.spawn_wave()
        if self.frames_nivel % 1800 == 0: # Cada 30 segundos sube nivel
            self.nivel += 1

        # Actualizar proyectiles
        self.balas_player.update()
        self.balas_enemigas.update()
        self.enemigos.update(self.player, self.balas_enemigas)
        
        # Colisión Balas Player -> Enemigo
        for b in self.balas_player:
            hits = sprite.spritecollide(b, self.enemigos, False)
            for h in hits:
                h.hp -= b.damage
                b.kill()
                if h.hp <= 0: 
                    h.kill()
                    self.score += 100
                    # Chance de soltar arma
                    if random.random() < 0.1:
                        self.items.add(Item(h.rect.x, h.rect.y, 'weapon'))

        # Colisión Balas Enemigas -> Jugador (SISTEMA PARRY)
        for b in self.balas_enemigas:
            if b.rect.colliderect(self.player.rect):
                if self.player.escudo_activo:
                    # PARRY EXITOSO: Reflejar bala
                    b.vel_x *= -1.5
                    b.vel_y *= -1.5
                    b.es_jugador = True
                    # Al ser parry, ahora pertenece al grupo de balas del player para dañar enemigos
                    self.balas_player.add(b)
                    self.balas_enemigas.remove(b)
                    self.score += 50
                else:
                    self.player.hp -= b.damage
                    b.kill()

        # Granadas
        for g in self.granadas_activas:
            if g.update(): # Si explotó
                # Crear área de daño (invisible aquí por brevedad, pero afecta enemigos)
                for e in self.enemigos:
                    if math.hypot(e.rect.centerx - g.rect.centerx, e.rect.centery - g.rect.centery) < 150:
                        e.hp -= 50
                g.kill()

        # Recoger items
        it_hit = sprite.spritecollide(self.player, self.items, True)
        for i in it_hit:
            if i.tipo == 'hp': self.player.hp = min(self.player.hp_max, self.player.hp + 20)
            if i.tipo == 'ammo': 
                for a in self.player.armas: a.municion = a.municion_max
            if i.tipo == 'shield': self.player.escudo_actual = self.player.escudo_max
            if i.tipo == 'weapon': self.player.armas.append(generar_arma_aleatoria())

        if self.player.hp <= 0:
            self.estado = "GAMEOVER"

    def draw(self):
        self.screen.fill(NEGRO)
        
        if self.estado == "MENU":
            txt = fuente_titulo.render("NEON REFLECTOR", True, CYAN_NEON)
            self.screen.blit(txt, (ANCHO//2 - txt.get_width()//2, ALTO//2 - 50))
            txt2 = fuente_hud.render("Presiona cualquier tecla para empezar", True, BLANCO)
            self.screen.blit(txt2, (ANCHO//2 - txt2.get_width()//2, ALTO//2 + 50))
        
        elif self.estado == "JUEGO":
            # Dibujar mundo con cámara
            for e in self.enemigos: self.screen.blit(e.image, self.camara.aplicar(e))
            for b in self.balas_player: self.screen.blit(b.image, self.camara.aplicar(b))
            for b in self.balas_enemigas: self.screen.blit(b.image, self.camara.aplicar(b))
            for i in self.items: self.screen.blit(i.image, self.camara.aplicar(i))
            for g in self.granadas_activas: self.screen.blit(g.image, self.camara.aplicar(g))
            
            # Dibujar Jugador
            self.screen.blit(self.player.image, self.camara.aplicar(self.player))
            if self.player.escudo_activo:
                draw.circle(self.screen, CYAN_NEON, self.camara.aplicar(self.player).center, 45, 2)
            
            # --- HUD ---
            # Superior Derecha: Vida
            draw.rect(self.screen, ROJO_NEON, (ANCHO-220, 20, 200, 20), 1)
            draw.rect(self.screen, VERDE_NEON, (ANCHO-220, 20, (self.player.hp/self.player.hp_max)*200, 20))
            
            # Superior Izquierda: Munición y Granadas
            arma = self.player.armas[self.player.arma_actual_idx]
            color_rar = RARIDADES.get(arma.rareza, BLANCO)
            txt_arma = fuente_hud.render(f"ARMA: {arma.nombre} ({arma.rareza})", True, color_rar)
            txt_mun = fuente_hud.render(f"MUNICIÓN: {arma.municion}/{arma.municion_max}", True, BLANCO)
            txt_gran = fuente_hud.render(f"GRANADAS: {self.player.granadas['comun']}", True, NARANJA_NEON)
            self.screen.blit(txt_arma, (20, 20))
            self.screen.blit(txt_mun, (20, 45))
            self.screen.blit(txt_gran, (20, 70))
            
            # Escudo
            draw.rect(self.screen, CYAN_NEON, (20, 100, 100, 10), 1)
            draw.rect(self.screen, CYAN_NEON, (20, 100, (self.player.escudo_actual/self.player.escudo_max)*100, 10))

            # Score y Nivel
            self.screen.blit(fuente_hud.render(f"SCORE: {self.score}  NIVEL: {self.nivel}", True, AMARILLO_NEON), (ANCHO//2 - 50, 20))

        elif self.estado == "GAMEOVER":
            txt = fuente_titulo.render("DERROTA", True, ROJO_NEON)
            self.screen.blit(txt, (ANCHO//2 - txt.get_width()//2, ALTO//2 - 50))
            txt2 = fuente_hud.render(f"Score Final: {self.score} - Presiona 'R' para reintentar", True, BLANCO)
            self.screen.blit(txt2, (ANCHO//2 - txt2.get_width()//2, ALTO//2 + 50))

        display.flip()

    def run(self):
        running = True
        while running:
            running = self.handle_input()
            self.logic()
            self.draw()
            self.reloj.tick(FPS)
        quit()

if __name__ == "__main__":
    game = NeonReflector()
    game.run()
