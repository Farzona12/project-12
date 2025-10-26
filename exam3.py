import psycopg2, asyncio
from aiogram import Bot ,Dispatcher ,types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.types.message import Message
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext


conn = psycopg2.connect(
    host="localhost",
    database="exam3",
    port=25312,
    user="postgres",
    password="1234"
)

cur = conn.cursor()


bot=Bot(token='8251651939:AAGOPOenWjz2BRnNusbQvGPlaxqzJWjj6DE')
dp=Dispatcher()


cur.execute("""
create table if not exists users (
    id serial primary key,
    telegram_id bigint unique not null,
    username varchar(50) unique not null,
    is_admin boolean default false,
    created_at date not null default now()
)
""")


cur.execute("""
create table if not exists dishs (
    id serial primary key,
    name varchar(100) not null,
    description text not null,
    price numeric not null,
    image text,
    created_at date not null default now()
)
""")


cur.execute("""
create table if not exists carts (
    id serial primary key,
    user_id int references users(id),
    dish_id int references dishs(id),
    quantity int not null check(quantity>0),
    created_at date not null default now()
)
""")


conn.commit()




# admins//////////////////////////////////////////////////////////////////////////////
add_dish_btn = KeyboardButton(text="Добавить блюдо")
view_dishes_btn = KeyboardButton(text="Просмотреть блюда")

keys_admin = ReplyKeyboardMarkup(
    keyboard=[[add_dish_btn, view_dishes_btn]],
    resize_keyboard=True
)


def btn_admin(pid):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Обновить блюдо", callback_data=f"update_{pid}")],
            [InlineKeyboardButton(text="Удалить блюдо", callback_data=f"delete_{pid}")]
        ]
)

# //////////////////////////////////////////////////////////////////////////////////




# users////////////////////////////////////////////////////////////////////////////
view_dishes_user_btn = KeyboardButton(text="Просмотреть блюда")
view_cart_btn = KeyboardButton(text="Просмотреть корзину")

keys_user = ReplyKeyboardMarkup(
    keyboard=[[view_dishes_user_btn, view_cart_btn]],
    resize_keyboard=True
)

def btn_cart(pid):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Удалить из корзины", callback_data=f"del_cart_{pid}")]
        ]
)


def btn_user(pid):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Добавить в корзину", callback_data=f"add_cart_{pid}")]
        ]
)

# /////////////////////////////////////////////////////////////////////////////////////////





class Dish(StatesGroup):
    name = State()
    description = State()
    price = State()
    image = State()



class Cart(StatesGroup):
    quantity = State()










#❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗❕❗
# funktsiya /myid baroi id poluchit kadan ay hdtona na vsakiy sluchay esli hotite poprobovat v roli admina
# napishite etot kod:
# update users set is_admin = true where telegram_id = myid


@dp.message(Command("myid"))
async def myid(message: types.Message):
    await message.answer(f"Your Telegram ID: {message.from_user.id}")









#///////////////////////////////////////////////////////////////////////////////////////


@dp.message(Command("start"))
async def auto_register(message:types.Message):
    telegram_id = message.from_user.id
    username = message.from_user.username or "User"

    cur.execute("select id, is_admin from users where telegram_id = %s", (telegram_id,))
    user = cur.fetchone()

    if not user:
        cur.execute("insert into users(telegram_id, username) values (%s, %s)", (telegram_id, username))
        conn.commit()
        is_admin = False

    else:
        is_admin = user[1]


    if is_admin:
        keyboard = keys_admin
        role_text = "You are admin"
        await message.answer(f"Hello, {username}! {role_text}", reply_markup=keyboard)
    else:
        keyboard = keys_user
        role_text = "You are user"
        await message.answer(f"Hello, {username}! {role_text}", reply_markup=keyboard)








#///////////////////////////////////////////////////////////////////////////////////////



@dp.message(lambda m: m.text == "Добавить блюдо")
async def add_dish_start(message: types.Message, state: FSMContext):
    await message.answer("Enter the name of the dish:")
    await state.set_state(Dish.name)


@dp.message(Dish.name)
async def add_dish_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Enter the description of the dish:")
    await state.set_state(Dish.description)


@dp.message(Dish.description)
async def add_dish_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("Enter the price of the dish:")
    await state.set_state(Dish.price)


@dp.message(Dish.price)
async def add_dish_price(message: types.Message, state: FSMContext):
    await state.update_data(price=float(message.text))
    await message.answer("If you want, send a link to the picture(if you dont want print 'not'):")
    await state.set_state(Dish.image)


@dp.message(Dish.image)
async def add_dish_image(message: types.Message, state: FSMContext):
    data = await state.get_data()
    if message.text.lower() == 'not':
        image = None
    else:
        image = message.text

    if 'pid' in data:
        cur.execute("update dishs set name = %s, description = %s, price = %s, image = %s where id = %s",
            (data['name'], data['description'], data['price'], image, data['pid']))
        await message.answer("Sucsesfuly update dish!")
    else:
        cur.execute("insert into dishs(name, description, price, image) values (%s, %s, %s, %s)",
            (data['name'], data['description'], data['price'], image)
        )
        await message.answer("Dish added successfully!")

    conn.commit()
    await state.clear()








#////////////////////////////////////////////////////////////////////////////////////////





@dp.message(lambda m: m.text == "Просмотреть блюда")
async def view_dishes(message: types.Message):
    telegram_id = message.from_user.id
    cur.execute("select is_admin from users where telegram_id = %s", (telegram_id,))
    is_admin = cur.fetchone()[0]

    cur.execute("select id, name, description, price, created_at from dishs")
    dishes = cur.fetchall()
    if not dishes:
        await message.answer("Dishs poka net.")
        return

    for dish in dishes:
        pid, name, desc, price, date = dish
        text = f"🏷️ Name: {name}\n📝 Description: {desc}\n💰 Price: {price}\n📅 Prepared: {date}"
        if is_admin:
            await message.answer(text, reply_markup=btn_admin(pid))
        else:
            await message.answer(text, reply_markup=btn_user(pid))






#/////////////////////////////////////////////////////////////////////////////////////////




@dp.message(lambda m: m.text == "Просмотреть корзину")
async def view_cart(message: types.Message):
    cur.execute("select id from users where telegram_id = %s", (message.from_user.id,))
    user_id = cur.fetchone()[0]
    cur.execute("select c.id, d.name, d.price, c.quantity, d.created_at, d.description from carts c join dishs d on c.dish_id = d.id where c.user_id = %s", (user_id,))
    items = cur.fetchall()
    if not items:
        await message.answer("The cart is empty.")
        return
    for c_id, name, price, qty, date, desc in items:
        await message.answer(f"🆔 ID: {c_id}\n🏷️ Name: {name}\n📝 Description: {desc}\n📝 Quantity: {qty}\n💰 Price: {price}\n📅 Prepared: {date}", reply_markup=btn_cart(c_id))



#/////////////////////////////////////////////////////////////////////////////////////////



@dp.callback_query(F.data.startswith("delete_"))
async def delete_dish(callback: CallbackQuery):
    pid = int(callback.data.split("_")[1])
    cur.execute("delete from carts where dish_id = %s", (pid,))
    cur.execute("delete from dishs where id = %s", (pid,))
    conn.commit()
    await callback.message.answer("Dish successfully deleted!")
    await callback.answer()



#/////////////////////////////////////////////////////////////////////////////////////////



@dp.callback_query(F.data.startswith("update_"))
async def update_dish(callback: CallbackQuery, state: FSMContext):
    pid = int(callback.data.split("_")[1])
    await state.update_data(pid=pid)
    await callback.message.answer("Enter new name of the dish")
    await state.set_state(Dish.name)
    await callback.answer()



#/////////////////////////////////////////////////////////////////////////////////////////


@dp.callback_query(F.data.startswith("del_cart_"))
async def del_cart(callback: CallbackQuery):
    pid = int(callback.data.replace("del_cart_", ""))
    cur.execute("delete from carts where id = %s", (pid,))
    conn.commit()
    await callback.message.answer("Dish removed from cart")
    await callback.answer()



#/////////////////////////////////////////////////////////////////////////////////////////


@dp.callback_query(F.data.startswith("add_cart_"))
async def add_to_cart(callback: CallbackQuery):
    pid = int(callback.data.replace("add_cart_", ""))
    telegram_id = callback.from_user.id


    cur.execute("select id from users where telegram_id = %s", (telegram_id,))
    user_id = cur.fetchone()[0]


    cur.execute("select id, quantity from carts where user_id = %s and dish_id = %s", (user_id, pid))
    existing = cur.fetchone()

    if existing:
        cur.execute("update carts set quantity = quantity + 1 where id = %s", (existing[0],))
    else:
        cur.execute("insert into carts(user_id, dish_id, quantity) values (%s, %s, 1)", (user_id, pid))

    conn.commit()
    await callback.message.answer("Successfully added dish to cart!")
    await callback.answer()



#/////////////////////////////////////////////////////////////////////////////////////////




if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))