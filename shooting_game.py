#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ツインビー風縦スクロールシューティングゲーム
"""

import pygame
import math
import random
from enum import Enum

# 初期化
pygame.init()

# 定数定義
SCREEN_WIDTH = 480
SCREEN_HEIGHT = 640
FPS = 60

# カラーパレット（パステルカラー）
COLORS = {
    'bg': (173, 216, 230),      # ライトブルー背景
    'player': (255, 182, 193),   # ライトピンク
    'enemy': (255, 218, 185),    # ピーチ
    'bullet': (255, 240, 245),   # ラベンダーブラッシュ
    'enemy_bullet': (255, 228, 196), # ビスク
    'powerup': (255, 255, 153),  # ライトイエロー
    'ui_text': (70, 70, 100),    # ダークグレイ
    'white': (255, 255, 255),
}


class GameState(Enum):
    """ゲーム状態"""
    TITLE = 1
    PLAYING = 2
    GAME_OVER = 3


class Player(pygame.sprite.Sprite):
    """プレイヤー機体クラス"""

    def __init__(self):
        super().__init__()
        self.size = 25
        self.create_image()
        self.rect = self.image.get_rect()
        self.rect.centerx = SCREEN_WIDTH // 2
        self.rect.bottom = SCREEN_HEIGHT - 30
        self.speed = 5
        self.shoot_cooldown = 0
        self.shoot_delay = 10  # フレーム数
        self.lives = 3
        self.power = 1  # パワーレベル（1-3）
        self.invincible = 0  # 無敵時間

    def create_image(self):
        """プレイヤーの外観を作成（可愛らしい機体）"""
        self.image = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)

        # 本体（円形）
        pygame.draw.circle(self.image, COLORS['player'],
                         (self.size, self.size), self.size)

        # 目
        pygame.draw.circle(self.image, COLORS['ui_text'],
                         (self.size - 8, self.size - 5), 4)
        pygame.draw.circle(self.image, COLORS['ui_text'],
                         (self.size + 8, self.size - 5), 4)

        # 翼（左）
        pygame.draw.polygon(self.image, (255, 200, 220),
                          [(5, self.size), (0, self.size + 10), (10, self.size + 5)])
        # 翼（右）
        pygame.draw.polygon(self.image, (255, 200, 220),
                          [(self.size * 2 - 5, self.size),
                           (self.size * 2, self.size + 10),
                           (self.size * 2 - 10, self.size + 5)])

    def update(self):
        """プレイヤーの更新"""
        # キー入力処理
        keys = pygame.key.get_pressed()

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.rect.x += self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.rect.y -= self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.rect.y += self.speed

        # 画面内に制限
        self.rect.left = max(0, self.rect.left)
        self.rect.right = min(SCREEN_WIDTH, self.rect.right)
        self.rect.top = max(SCREEN_HEIGHT // 2, self.rect.top)  # 上半分には行けない
        self.rect.bottom = min(SCREEN_HEIGHT, self.rect.bottom)

        # ショットクールダウン
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

        # 無敵時間
        if self.invincible > 0:
            self.invincible -= 1

    def shoot(self):
        """弾を発射"""
        if self.shoot_cooldown == 0:
            bullets = []

            if self.power == 1:
                # 通常ショット
                bullets.append(Bullet(self.rect.centerx, self.rect.top))
            elif self.power == 2:
                # 2way
                bullets.append(Bullet(self.rect.centerx - 10, self.rect.top))
                bullets.append(Bullet(self.rect.centerx + 10, self.rect.top))
            else:  # power == 3
                # 3way
                bullets.append(Bullet(self.rect.centerx, self.rect.top))
                bullets.append(Bullet(self.rect.centerx - 15, self.rect.top, angle=-15))
                bullets.append(Bullet(self.rect.centerx + 15, self.rect.top, angle=15))

            self.shoot_cooldown = self.shoot_delay
            return bullets
        return []

    def hit(self):
        """ダメージを受けた時の処理"""
        if self.invincible == 0:
            self.lives -= 1
            self.invincible = 120  # 2秒間無敵
            if self.power > 1:
                self.power -= 1
            return True
        return False


class Bullet(pygame.sprite.Sprite):
    """プレイヤーの弾クラス"""

    def __init__(self, x, y, angle=0):
        super().__init__()
        self.image = pygame.Surface((8, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(self.image, COLORS['bullet'], (0, 0, 8, 12))
        pygame.draw.ellipse(self.image, (255, 255, 255), (2, 2, 4, 8))

        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.centery = y
        self.speed = 10

        # 角度による速度成分
        self.angle = angle
        self.dx = math.sin(math.radians(angle)) * self.speed
        self.dy = -self.speed

    def update(self):
        """弾の更新"""
        self.rect.x += self.dx
        self.rect.y += self.dy

        # 画面外に出たら削除
        if self.rect.bottom < 0 or self.rect.left < 0 or self.rect.right > SCREEN_WIDTH:
            self.kill()


class Enemy(pygame.sprite.Sprite):
    """敵機クラス"""

    def __init__(self, x, y, enemy_type=0):
        super().__init__()
        self.enemy_type = enemy_type
        self.size = 20
        self.create_image()
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.centery = y
        self.hp = 1 + enemy_type
        self.speed = 2
        self.move_pattern = enemy_type
        self.time = 0
        self.shoot_cooldown = random.randint(60, 180)

    def create_image(self):
        """敵の外観を作成"""
        self.image = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)

        if self.enemy_type == 0:
            # タイプ0: シンプルな円形
            pygame.draw.circle(self.image, COLORS['enemy'],
                             (self.size, self.size), self.size)
            pygame.draw.circle(self.image, (255, 200, 150),
                             (self.size, self.size), self.size - 5)
        elif self.enemy_type == 1:
            # タイプ1: 三角形
            pygame.draw.polygon(self.image, (255, 200, 200),
                              [(self.size, self.size * 2),
                               (0, 0),
                               (self.size * 2, 0)])
            pygame.draw.polygon(self.image, (255, 220, 220),
                              [(self.size, self.size * 2 - 10),
                               (5, 5),
                               (self.size * 2 - 5, 5)])
        else:
            # タイプ2: 四角形
            pygame.draw.rect(self.image, (200, 200, 255),
                           (0, 0, self.size * 2, self.size * 2))
            pygame.draw.rect(self.image, (220, 220, 255),
                           (5, 5, self.size * 2 - 10, self.size * 2 - 10))

    def update(self):
        """敵の更新"""
        self.time += 1

        # 移動パターン
        if self.move_pattern == 0:
            # 直進
            self.rect.y += self.speed
        elif self.move_pattern == 1:
            # 蛇行
            self.rect.y += self.speed
            self.rect.x += math.sin(self.time * 0.1) * 3
        else:
            # ジグザグ
            self.rect.y += self.speed
            if self.time % 60 < 30:
                self.rect.x += 2
            else:
                self.rect.x -= 2

        # 画面外に出たら削除
        if self.rect.top > SCREEN_HEIGHT or self.rect.right < 0 or self.rect.left > SCREEN_WIDTH:
            self.kill()

        # ショットクールダウン
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

    def shoot(self, player_pos):
        """敵の弾を発射"""
        if self.shoot_cooldown == 0 and self.rect.top > 0:
            self.shoot_cooldown = random.randint(120, 240)
            return EnemyBullet(self.rect.centerx, self.rect.bottom, player_pos)
        return None


class EnemyBullet(pygame.sprite.Sprite):
    """敵の弾クラス"""

    def __init__(self, x, y, target_pos):
        super().__init__()
        self.image = pygame.Surface((10, 10), pygame.SRCALPHA)
        pygame.draw.circle(self.image, COLORS['enemy_bullet'], (5, 5), 5)
        pygame.draw.circle(self.image, (255, 200, 150), (5, 5), 3)

        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.centery = y

        # プレイヤーに向かう方向を計算
        dx = target_pos[0] - x
        dy = target_pos[1] - y
        distance = math.sqrt(dx**2 + dy**2)

        if distance > 0:
            self.speed = 4
            self.dx = (dx / distance) * self.speed
            self.dy = (dy / distance) * self.speed
        else:
            self.dx = 0
            self.dy = self.speed

    def update(self):
        """弾の更新"""
        self.rect.x += self.dx
        self.rect.y += self.dy

        # 画面外に出たら削除
        if (self.rect.top > SCREEN_HEIGHT or self.rect.bottom < 0 or
            self.rect.left > SCREEN_WIDTH or self.rect.right < 0):
            self.kill()


class PowerUp(pygame.sprite.Sprite):
    """パワーアップアイテムクラス"""

    def __init__(self, x, y):
        super().__init__()
        self.size = 15
        self.image = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)

        # ベル型のアイテム
        pygame.draw.circle(self.image, COLORS['powerup'],
                         (self.size, self.size), self.size)
        pygame.draw.circle(self.image, (255, 255, 200),
                         (self.size, self.size), self.size - 5)
        # 星マーク
        pygame.draw.circle(self.image, (255, 200, 100),
                         (self.size, self.size), 5)

        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.centery = y
        self.speed = 2

    def update(self):
        """アイテムの更新"""
        self.rect.y += self.speed

        # 画面外に出たら削除
        if self.rect.top > SCREEN_HEIGHT:
            self.kill()


class Game:
    """ゲームメインクラス"""

    def __init__(self):
        """ゲームの初期化"""
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("ツインビー風シューティング")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)

        self.reset_game()

    def reset_game(self):
        """ゲームをリセット"""
        self.state = GameState.PLAYING
        self.score = 0
        self.wave = 1
        self.wave_timer = 0

        # スプライトグループ
        self.all_sprites = pygame.sprite.Group()
        self.bullets = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()
        self.enemy_bullets = pygame.sprite.Group()
        self.powerups = pygame.sprite.Group()

        # プレイヤー作成
        self.player = Player()
        self.all_sprites.add(self.player)

        # 背景スクロール
        self.bg_scroll = 0

    def spawn_wave(self):
        """ウェーブの敵を生成"""
        wave_patterns = [
            # Wave 1-3: 基本パターン
            [(i * 60, -50, 0) for i in range(5)],
            # Wave 4-6: 蛇行パターン
            [(100 + i * 80, -50 - i * 30, 1) for i in range(4)],
            # Wave 7-9: ジグザグ
            [(50 + i * 100, -100, 2) for i in range(4)],
            # Wave 10+: ミックス
            [(100, -50, 0), (200, -80, 1), (300, -50, 0), (380, -80, 2)],
        ]

        pattern_index = min((self.wave - 1) % len(wave_patterns), len(wave_patterns) - 1)
        pattern = wave_patterns[pattern_index]

        for x, y, enemy_type in pattern:
            enemy = Enemy(x, y, enemy_type)
            self.enemies.add(enemy)
            self.all_sprites.add(enemy)

    def handle_collisions(self):
        """衝突判定処理"""
        # プレイヤーの弾と敵の衝突
        for bullet in self.bullets:
            hit_enemies = pygame.sprite.spritecollide(bullet, self.enemies, False)
            if hit_enemies:
                bullet.kill()
                for enemy in hit_enemies:
                    enemy.hp -= 1
                    if enemy.hp <= 0:
                        self.score += 100 * (enemy.enemy_type + 1)
                        enemy.kill()
                        # 10%の確率でパワーアップ出現
                        if random.random() < 0.1:
                            powerup = PowerUp(enemy.rect.centerx, enemy.rect.centery)
                            self.powerups.add(powerup)
                            self.all_sprites.add(powerup)

        # 敵の弾とプレイヤーの衝突
        if pygame.sprite.spritecollide(self.player, self.enemy_bullets, True):
            self.player.hit()

        # 敵とプレイヤーの衝突
        if pygame.sprite.spritecollide(self.player, self.enemies, True):
            self.player.hit()

        # パワーアップとプレイヤーの衝突
        hit_powerups = pygame.sprite.spritecollide(self.player, self.powerups, True)
        for powerup in hit_powerups:
            if self.player.power < 3:
                self.player.power += 1
            self.score += 500

    def draw_background(self):
        """背景を描画"""
        # 背景スクロール
        self.bg_scroll += 1
        if self.bg_scroll >= SCREEN_HEIGHT:
            self.bg_scroll = 0

        # 基本背景
        self.screen.fill(COLORS['bg'])

        # グリッド模様
        grid_size = 40
        for y in range(-grid_size, SCREEN_HEIGHT + grid_size, grid_size):
            y_pos = (y + self.bg_scroll) % SCREEN_HEIGHT
            pygame.draw.line(self.screen, (150, 200, 220),
                           (0, y_pos), (SCREEN_WIDTH, y_pos), 1)

        for x in range(0, SCREEN_WIDTH, grid_size):
            pygame.draw.line(self.screen, (150, 200, 220),
                           (x, 0), (x, SCREEN_HEIGHT), 1)

    def draw_ui(self):
        """UIを描画"""
        # スコア
        score_text = self.small_font.render(f"SCORE: {self.score}", True, COLORS['ui_text'])
        self.screen.blit(score_text, (10, 10))

        # ライフ
        life_text = self.small_font.render(f"LIFE:", True, COLORS['ui_text'])
        self.screen.blit(life_text, (10, 40))
        for i in range(self.player.lives):
            pygame.draw.circle(self.screen, COLORS['player'], (70 + i * 25, 50), 8)

        # パワーレベル
        power_text = self.small_font.render(f"POWER: {self.player.power}", True, COLORS['ui_text'])
        self.screen.blit(power_text, (10, 70))

        # ウェーブ
        wave_text = self.small_font.render(f"WAVE: {self.wave}", True, COLORS['ui_text'])
        self.screen.blit(wave_text, (SCREEN_WIDTH - 120, 10))

    def draw_game_over(self):
        """ゲームオーバー画面を描画"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(200)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        game_over_text = self.font.render("GAME OVER", True, COLORS['white'])
        score_text = self.font.render(f"SCORE: {self.score}", True, COLORS['white'])
        restart_text = self.small_font.render("Press R to Restart", True, COLORS['white'])

        self.screen.blit(game_over_text,
                        (SCREEN_WIDTH // 2 - game_over_text.get_width() // 2, 250))
        self.screen.blit(score_text,
                        (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 300))
        self.screen.blit(restart_text,
                        (SCREEN_WIDTH // 2 - restart_text.get_width() // 2, 400))

    def run(self):
        """メインゲームループ"""
        running = True

        while running:
            self.clock.tick(FPS)

            # イベント処理
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False

                    if self.state == GameState.PLAYING:
                        if event.key == pygame.K_SPACE:
                            # オートショット（キーを押し続ける）
                            pass

                    elif self.state == GameState.GAME_OVER:
                        if event.key == pygame.K_r:
                            self.reset_game()

            if self.state == GameState.PLAYING:
                # ゲームプレイ中の処理

                # オートショット
                keys = pygame.key.get_pressed()
                if keys[pygame.K_SPACE]:
                    new_bullets = self.player.shoot()
                    for bullet in new_bullets:
                        self.bullets.add(bullet)
                        self.all_sprites.add(bullet)

                # 敵の発射
                for enemy in self.enemies:
                    bullet = enemy.shoot((self.player.rect.centerx, self.player.rect.centery))
                    if bullet:
                        self.enemy_bullets.add(bullet)
                        self.all_sprites.add(bullet)

                # ウェーブ管理
                self.wave_timer += 1
                if len(self.enemies) == 0 and self.wave_timer > 120:
                    self.wave += 1
                    self.wave_timer = 0
                    self.spawn_wave()

                # スプライト更新
                self.all_sprites.update()

                # 衝突判定
                self.handle_collisions()

                # ゲームオーバー判定
                if self.player.lives <= 0:
                    self.state = GameState.GAME_OVER

            # 描画
            self.draw_background()

            # 無敵時間の点滅表現
            if self.player.invincible == 0 or self.player.invincible % 10 < 5:
                self.all_sprites.draw(self.screen)
            else:
                # プレイヤー以外を描画
                for sprite in self.all_sprites:
                    if sprite != self.player:
                        self.screen.blit(sprite.image, sprite.rect)

            self.draw_ui()

            if self.state == GameState.GAME_OVER:
                self.draw_game_over()

            pygame.display.flip()

        pygame.quit()


def main():
    """メイン関数"""
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
