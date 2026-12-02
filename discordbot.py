import random
import discord
from discord.ext import commands

# 1. 봇 권한 설정
intents = discord.Intents.default()
intents.message_content = True

# 2. 봇 생성
bot = commands.Bot(command_prefix="!", intents=intents)

# 유저별 게임 데이터
games = {}


@bot.event
async def on_ready():
    print(f"장애물 피하기 봇 준비 완료: {bot.user.name}")


# 3. 게임 시작
@bot.command()
async def 시작(ctx):
    uid = ctx.author.id

    if uid in games:
        await ctx.send("이미 게임 중이야! `!왼쪽` 또는 `!오른쪽`을 입력해.")
        return

    games[uid] = {
        "lane": 1,
        "score": 0,
        "streak": 0,
        "barrels": 0,
        "votes": 0,
        "stage": 1,
    }

    await ctx.send(
        "🎮 **장애물 피하기 시작!**\n"
        "⬅️ `!왼쪽` | ➡️ `!오른쪽`\n"
        "🛢️ 2연속 회피 시 보호막 획득!\n"
        "🛡️ 보호막은 충돌을 1회 막아 줘!\n"
        "🌊 보호막 2개를 모으면 다음 스테이지로 이동!\n"
        "🗳️ 탈출권을 5개 모으면 탈출 엔딩이 나와!"
    )


# 4. 이동 및 게임 진행
async def move(ctx, direction):
    uid = ctx.author.id

    if uid not in games:
        await ctx.send("먼저 `!시작`으로 게임을 시작해!")
        return

    game = games[uid]

    # 좌우 이동
    if direction == "left":
        game["lane"] = max(0, game["lane"] - 1)
    else:
        game["lane"] = min(2, game["lane"] + 1)

    lanes = ["왼쪽", "중앙", "오른쪽"]
    obstacle = random.randint(0, 2)

    await ctx.send(
        f"🚧 장애물 위치: {lanes[obstacle]}\n"
        f"📍 현재 위치: {lanes[game['lane']]}"
    )

    # 장애물 충돌 판정
    if game["lane"] == obstacle:
        # 보호막이 있으면 자동 소모
        if game["barrels"] > 0:
            game["barrels"] -= 1
            game["streak"] = 0
            game["score"] += 1

            await ctx.send(
                "🛢️ **보호막 발동!**\n"
                "💥 장애물 충돌을 막았어!\n"
                f"남은 보호막: {game['barrels']}개\n"
                f"🏆 생존 점수: {game['score']}\n"
                "🔥 연속 회피 기록이 초기화됐어!"
            )
            return

        # 보호막이 없으면 게임 오버
        score = game["score"]
        votes = game["votes"]
        stage = game["stage"]
        del games[uid]

        await ctx.send(
            "💥 **장애물 충돌! 게임 오버!**\n"
            f"🏆 최종 생존 점수: {score}\n"
            f"🗳️ 모은 탈출권: {votes}개\n"
            f"📍 도달 스테이지: {stage}"
        )
        return

    # 회피 성공
    game["score"] += 1
    game["streak"] += 1

    message = (
        "✅ **회피 성공!**\n"
        f"🏆 생존 점수: {game['score']}\n"
    )

    # 2연속 회피 보상
    if game["streak"] >= 2:
        game["streak"] = 0

        if game["stage"] == 1:
            game["barrels"] += 1
            message += (
                "🛢️ **보호막 획득!**\n"
                f"현재 보호막: {game['barrels']}개\n"
            )

            # 보호막 2개를 모으면 다음 스테이지
            if game["barrels"] >= 2:
                game["stage"] = 2
                message += (
                    "\n🌊 바다를 건너 새로운 장소에 도착했어!\n"
                    "🏝️ **다음 스테이지: 바다 밑바닥**\n"
                    "🗳️ 이제 2연속 회피 보상은 탈출권이야!\n"
                )
        else:
            game["votes"] += 1
            message += (
                "🗳️ **탈출권 획득!**\n"
                f"현재 탈출권: {game['votes']}개\n"
            )

            # 탈출권 5개를 모으면 엔딩
            if game["votes"] >= 5:
                score = game["score"]
                votes = game["votes"]
                del games[uid]

                message += (
                    "\n✨ **탈출권 5개를 모두 모았다!**\n"
                    "🌊 바닷속 깊은 곳에서 거대한 문이 열리기 시작한다...\n"
                    "\n🧭 **안내자:** 마침내 여기까지 왔구나.\n"
                    "🔑 **안내자:** 네가 모은 탈출권이 문을 열 열쇠다.\n"
                    "\n🚪 문 너머로 눈부신 빛이 쏟아진다.\n"
                    "🏝️ **탈출 성공!** 너는 마침내 바다 밑 세계를 벗어났다!\n"
                    "\n🎉 **GAME CLEAR!**\n"
                    f"🏆 최종 생존 점수: {score}\n"
                    f"🗳️ 최종 탈출권: {votes}개"
                )
                await ctx.send(message)
                return
    else:
        message += f"🔥 다음 보상까지 {2 - game['streak']}번 연속 회피!\n"

    message += (
        f"\n🛢️ 보호막: {game['barrels']}개"
        f"\n🗳️ 탈출권: {game['votes']}개"
        f"\n📍 현재 스테이지: {game['stage']}"
    )

    await ctx.send(message)


# 5. 이동 명령어
@bot.command()
async def 왼쪽(ctx):
    await move(ctx, "left")


@bot.command()
async def 오른쪽(ctx):
    await move(ctx, "right")


# 6. 점수 및 상태 확인
@bot.command()
async def 점수(ctx):
    game = games.get(ctx.author.id)

    if not game:
        await ctx.send("진행 중인 게임이 없어! `!시작`으로 시작해.")
        return

    stage_name = "장애물 피하기" if game["stage"] == 1 else "바다 밑바닥"

    await ctx.send(
        f"🏆 생존 점수: {game['score']}\n"
        f"🔥 연속 회피: {game['streak']}/2\n"
        f"🛢️ 보호막: {game['barrels']}개\n"
        f"🗳️ 탈출권: {game['votes']}개\n"
        f"📍 스테이지 {game['stage']}: {stage_name}"
    )


# 7. 게임 종료
@bot.command()
async def 종료(ctx):
    uid = ctx.author.id

    if uid in games:
        del games[uid]
        await ctx.send("🛑 게임을 종료했어!")
    else:
        await ctx.send("진행 중인 게임이 없어.")


# 8. 봇 실행
# 아래 문자열을 새로 발급한 봇 토큰으로 바꿔 줘.
bot.run("여기에_새로_발급받은_봇_토큰")