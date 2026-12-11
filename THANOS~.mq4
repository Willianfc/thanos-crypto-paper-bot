/*
   G e n e r a t e d  by ex4-to-mq4 decompiler FREEWARE 4.0.509.5
   Website: H Ttp :// w w w. M E taQ UoT ES .ne T
   E-mail : S u p P oRt@ m e t A Q U ot E s .n Et
*/
#property copyright "Copyright © 2011, cmillion@narod.ru"
#property link      "http://cmillion.narod.ru"

extern bool Allow_BUY = TRUE;
extern bool Allow_SELL = TRUE;
extern bool EA_makes_first_order = TRUE;
extern bool Open_order_on_trend = FALSE;
extern int First_step = 10;
extern int Minimum_price_distance = 30;
extern int Move_step = 5;
extern int Distance_between_orders = 30;
extern double Maximum_allowed_loss = 100000.0;
extern double Close_loss_by_drawdown = 10.0;
extern double Order_lotsize = 0.1;
extern double Increase_lotsize_by = 0.0;
extern double Multiply_lotsize_by = 1.5;
extern int Round_lotsize_to_decimals = 2;
extern double Profit_for_closing_2_directions = 10.0;
extern double Profit_for_closing_1_direction = 50.0;
extern int Auto_calculated_profit = 50;
extern double Loss_for_closing = 100000.0;
extern string __________ = "";
extern string Trailing_settings = "0-Off  1-Candles  2-Fractals  3-Points";
extern int Trailing_type = 1;
extern int Trailing_step = 0;
extern int Minimum_trailing_profit = 10;
extern int Padding_by_fractals_or_candles = 0;
extern int Timeframe_fractals_or_candles = 15;
extern string ___________ = "";
extern string Other_settings = "";
extern int Magic = 777;
extern int Font_size = 10;
extern color Color_information = Lime;
extern int Stoploss = 0;
extern int Takeprofit = 0;
extern string ____________ = "";
extern string Indicator_settings = "RSI";
extern bool Opening_1_order_on_indicators = FALSE;
extern int Oversold_zone = 15;
extern int Overbought_zone = 85;
extern int RSI_Period = 5;
extern int Timeframe_indicator = 0;
extern string _____________ = "";
extern string Trading_hours = "";
extern int StartHour = 0;
extern int EndHour = 24;
bool Gi_unused_312;
double G_tickvalue_316;
int Gi_324;
int Gi_unused_328 = 3456;
int G_acc_number_332;
int G_slippage_336;
string Gs_340;

// E37F0136AA3FFAF149B351F6A4C948E9
int init() {
   Gs_340 = " " + AccountCurrency();
   G_tickvalue_316 = MarketInfo(Symbol(), MODE_TICKVALUE);
   Timeframe_fractals_or_candles = f0_0(Timeframe_fractals_or_candles);
   if (Digits == 5 || Digits == 3) G_slippage_336 = 30;
   Comment("Grid");
   Gi_324 = MarketInfo(Symbol(), MODE_STOPLEVEL);
   if (Distance_between_orders < Gi_324) {
      Alert("Distance_between_orders less STOPLEVEL, changed to ", Gi_324);
      Distance_between_orders = Gi_324;
   }
   if (First_step < Gi_324) {
      Alert("First_step less STOPLEVEL, changed to ", Gi_324);
      First_step = Gi_324;
   }
   int y_0 = Font_size + Font_size / 2;
   ObjectCreate("Balance", OBJ_LABEL, 0, 0, 0);
   ObjectSet("Balance", OBJPROP_CORNER, 1);
   ObjectSet("Balance", OBJPROP_XDISTANCE, 5);
   ObjectSet("Balance", OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectCreate("Equity", OBJ_LABEL, 0, 0, 0);
   ObjectSet("Equity", OBJPROP_CORNER, 1);
   ObjectSet("Equity", OBJPROP_XDISTANCE, 5);
   ObjectSet("Equity", OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectCreate("FreeMargin", OBJ_LABEL, 0, 0, 0);
   ObjectSet("FreeMargin", OBJPROP_CORNER, 1);
   ObjectSet("FreeMargin", OBJPROP_XDISTANCE, 5);
   ObjectSet("FreeMargin", OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   G_acc_number_332 = AccountNumber();
   Gi_unused_312 = (!IsDemo()) && (!IsTesting());
   ObjectCreate("ProfitB", OBJ_LABEL, 0, 0, 0);
   ObjectSet("ProfitB", OBJPROP_CORNER, 1);
   ObjectSet("ProfitB", OBJPROP_XDISTANCE, 5);
   ObjectSet("ProfitB", OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectCreate("ProfitS", OBJ_LABEL, 0, 0, 0);
   ObjectSet("ProfitS", OBJPROP_CORNER, 1);
   ObjectSet("ProfitS", OBJPROP_XDISTANCE, 5);
   ObjectSet("ProfitS", OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectCreate("Profit", OBJ_LABEL, 0, 0, 0);
   ObjectSet("Profit", OBJPROP_CORNER, 1);
   ObjectSet("Profit", OBJPROP_XDISTANCE, 5);
   ObjectSet("Profit", OBJPROP_YDISTANCE, y_0);
   y_0 += 3 * Font_size;
   int count_4 = 0;
   string name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, "--------------------------------------------------------", Font_size, "Arial", Aqua);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += 3 * Font_size;
   ObjectSetText(name_8, "Parameter set", Font_size + 2, "Arial", Aqua);
   count_4++;
   name_8 = "Param" + count_4;
   string str_concat_16 = "";
   if (Allow_BUY) str_concat_16 = "Buy ";
   if (Allow_SELL) str_concat_16 = StringConcatenate(str_concat_16, "Sell ");
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, StringConcatenate("Allowed ", str_concat_16), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Object" + count_4;
   if (!Open_order_on_trend) {
      ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
      ObjectSet(name_8, OBJPROP_CORNER, 1);
      ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
      ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
      y_0 += Font_size * 2;
      ObjectSetText(name_8, "Do not open orders on a trend ", Font_size, "Arial", Color_information);
      count_4++;
      name_8 = "Object" + count_4;
   }
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   if (EA_makes_first_order) ObjectSetText(name_8, "Expert advisor initiate first order", Font_size, "Arial", Color_information);
   else ObjectSetText(name_8, "Expert advisor await first order", Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, StringConcatenate("The first step ", First_step, " п"), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, StringConcatenate("The minimum distance to the price ", Minimum_price_distance, " п"), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, StringConcatenate("Step change orders ", Move_step, " п"), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, StringConcatenate("Step between orders ", Distance_between_orders, " п"), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, "--------------------------------------------------------", Font_size, "Arial", Aqua);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 35);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   ObjectSetText(name_8, "Do not open order in this direction", Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate("Char.b", OBJ_LABEL, 0, 0, 0);
   ObjectSet("Char.b", OBJPROP_CORNER, 1);
   ObjectSet("Char.b", OBJPROP_XDISTANCE, 5);
   ObjectSet("Char.b", OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText("Char.b", CharToStr(233), Font_size, "Wingdings", Lime);
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 35);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   ObjectSetText(name_8, StringConcatenate("when the loss ", Maximum_allowed_loss, Gs_340), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate("Char.s", OBJ_LABEL, 0, 0, 0);
   ObjectSet("Char.s", OBJPROP_CORNER, 1);
   ObjectSet("Char.s", OBJPROP_XDISTANCE, 5);
   ObjectSet("Char.s", OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText("Char.s", CharToStr(234), Font_size, "Wingdings", Lime);
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, "--------------------------------------------------------", Font_size, "Arial", Aqua);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 35);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size;
   ObjectSetText(name_8, "closing of the general profit of", Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate("Char.op", OBJ_LABEL, 0, 0, 0);
   ObjectSet("Char.op", OBJPROP_CORNER, 1);
   ObjectSet("Char.op", OBJPROP_XDISTANCE, 5);
   ObjectSet("Char.op", OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size;
   ObjectSetText("Char.op", CharToStr(75), Font_size + 2, "Wingdings", Silver);
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 35);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, StringConcatenate("at drawdown ", Close_loss_by_drawdown, Gs_340), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, "--------------------------------------------------------", Font_size, "Arial", Aqua);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, StringConcatenate("Startiong lot ", DoubleToStr(Order_lotsize, 2), " + ", DoubleToStr(Increase_lotsize_by, 2), " х ", DoubleToStr(Multiply_lotsize_by,
      2)), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, StringConcatenate("Profit for closing all ", Profit_for_closing_2_directions, Gs_340), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   if (Auto_calculated_profit == 0) f0_5("Profit_for_closing_1_direction", StringConcatenate("Profit closing directions ", Profit_for_closing_1_direction, Gs_340), 5, y_0, Color_information);
   else {
      f0_5("StopProfit1", StringConcatenate("Auto Profit closing ", Auto_calculated_profit), 5, y_0, Color_information);
      y_0 += Font_size * 2;
      f0_5("StopProfit2", StringConcatenate("Auto Profit closing ", Auto_calculated_profit), 5, y_0, Color_information);
   }
   y_0 += 2 * Font_size;
   count_4++;
   name_8 = "Param" + count_4;
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, StringConcatenate("Close loss buy/sell ", Loss_for_closing, Gs_340), Font_size, "Arial", Color_information);
   count_4++;
   name_8 = "Param" + count_4;
   if (Trailing_type != 0) {
      if (Trailing_type == 1) str_concat_16 = StringConcatenate("The candles ", f0_4(Timeframe_fractals_or_candles), " +- ", Padding_by_fractals_or_candles);
      if (Trailing_type == 2) str_concat_16 = StringConcatenate("The fractals ", f0_4(Timeframe_fractals_or_candles), " ", f0_4(Timeframe_fractals_or_candles), " +- ", Padding_by_fractals_or_candles);
      if (Trailing_type > 2) str_concat_16 = StringConcatenate("Pips ", Trailing_type, " п");
      if (Trailing_step > 0) str_concat_16 = StringConcatenate(str_concat_16, "  increment ", Trailing_step, " п", "  minimum profit trail ", Minimum_trailing_profit, " п");
      ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
      ObjectSet(name_8, OBJPROP_CORNER, 1);
      ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
      ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
      y_0 += Font_size * 2;
      ObjectSetText(name_8, StringConcatenate("Trailing_type ", str_concat_16), Font_size, "Arial", Color_information);
      count_4++;
      name_8 = "Param" + count_4;
   }
   ObjectCreate(name_8, OBJ_LABEL, 0, 0, 0);
   ObjectSet(name_8, OBJPROP_CORNER, 1);
   ObjectSet(name_8, OBJPROP_XDISTANCE, 5);
   ObjectSet(name_8, OBJPROP_YDISTANCE, y_0);
   y_0 += Font_size * 2;
   ObjectSetText(name_8, "--------------------------------------------------------", Font_size, "Arial", Aqua);
   count_4++;
   name_8 = "Param" + count_4;
   Close_loss_by_drawdown = -1.0 * Close_loss_by_drawdown;
   Maximum_allowed_loss = -1.0 * Maximum_allowed_loss;
   Loss_for_closing = -1.0 * Loss_for_closing;
   return (0);
}

// 52D46093050F38C27267BCE42543EF60
int deinit() {
   ObjectsDeleteAll(0);
   return (0);
}

// EA2B2676C28C0DB26D39331A336C6B92
int start() {
   double price_0;
   double Ld_8;
   double Ld_16;
   double Ld_24;
   double Ld_32;
   double order_lots_40;
   double price_48;
   double price_56;
   double price_64;
   double price_72;
   int Li_80;
   int Li_84;
   int Li_88;
   int Li_92;
   int cmd_96;
   int ticket_100;
   int ticket_104;
   double price_108;
   double price_116;
   double price_124;
   double price_132;
   double price_140;
   double price_148;
   double Ld_156;
   double Ld_164;
   double price_172;
   double price_180;
   double price_188;
   double Ld_196;
   double Ld_204;
   double price_212;
   double lots_220;
   double irsi_228;
   for (int pos_236 = 0; pos_236 < OrdersTotal(); pos_236++) {
      if (OrderSelect(pos_236, SELECT_BY_POS, MODE_TRADES)) {
         if (OrderSymbol() == Symbol() && Magic == OrderMagicNumber()) {
            cmd_96 = OrderType();
            order_lots_40 = OrderLots();
            price_0 = NormalizeDouble(OrderOpenPrice(), Digits);
            price_64 = NormalizeDouble(OrderStopLoss(), Digits);
            price_72 = NormalizeDouble(OrderTakeProfit(), Digits);
            price_48 = price_64;
            price_56 = price_72;
            if (cmd_96 == OP_BUYSTOP) {
               Li_88++;
               if (price_108 < price_0 || price_108 == 0.0) price_108 = price_0;
               ticket_100 = OrderTicket();
               price_140 = price_0;
            }
            if (cmd_96 == OP_SELLSTOP) {
               Li_92++;
               if (price_132 > price_0 || price_132 == 0.0) price_132 = price_0;
               ticket_104 = OrderTicket();
               price_148 = price_0;
            }
            if (cmd_96 == OP_BUY) {
               Li_80++;
               Ld_24 += order_lots_40;
               Ld_164 += price_0 * order_lots_40;
               if (price_108 < price_0 || price_108 == 0.0) price_108 = price_0;
               if (price_116 > price_0 || price_116 == 0.0) price_116 = price_0;
               Ld_16 += OrderProfit() + OrderSwap() + OrderCommission();
               if (price_64 == 0.0 && Stoploss >= Gi_324 && Stoploss != 0) price_48 = NormalizeDouble(price_0 - Stoploss * Point, Digits);
               else price_48 = price_64;
               if (price_72 == 0.0 && Takeprofit >= Gi_324 && Takeprofit != 0) price_56 = NormalizeDouble(price_0 + Takeprofit * Point, Digits);
               else price_56 = price_72;
               if (price_48 > price_64 || price_56 != price_72)
                  if (!OrderModify(OrderTicket(), price_0, price_48, price_56, 0, White)) Print("Error OrderModify ", GetLastError());
            }
            if (cmd_96 == OP_SELL) {
               Li_84++;
               Ld_32 += order_lots_40;
               Ld_156 += price_0 * order_lots_40;
               if (price_132 > price_0 || price_132 == 0.0) price_132 = price_0;
               if (price_124 < price_0 || price_124 == 0.0) price_124 = price_0;
               Ld_8 += OrderProfit() + OrderSwap() + OrderCommission();
               if (price_64 == 0.0 && Stoploss >= Gi_324 && Stoploss != 0) price_48 = NormalizeDouble(price_0 + Stoploss * Point, Digits);
               else price_48 = price_64;
               if (price_72 == 0.0 && Takeprofit >= Gi_324 && Takeprofit != 0) price_56 = NormalizeDouble(price_0 - Takeprofit * Point, Digits);
               else price_56 = price_72;
               if (price_48 < price_64 || (price_64 == 0.0 && price_48 != 0.0) || price_56 != price_72)
                  if (!OrderModify(OrderTicket(), price_0, price_48, price_56, 0, White)) Print("Error OrderModify ", GetLastError());
            }
         }
      }
   }
   ObjectDelete("SLb");
   ObjectDelete("SLs");
   if (Li_80 > 0) {
      price_172 = NormalizeDouble(Ld_164 / Ld_24, Digits);
      ObjectCreate("SLb", OBJ_ARROW, 0, Time[0], price_172, 0, 0, 0, 0);
      ObjectSet("SLb", OBJPROP_ARROWCODE, SYMBOL_RIGHTPRICE);
      ObjectSet("SLb", OBJPROP_COLOR, Blue);
   }
   if (Li_84 > 0) {
      price_180 = NormalizeDouble(Ld_156 / Ld_32, Digits);
      ObjectCreate("SLs", OBJ_ARROW, 0, Time[0], price_180, 0, 0, 0, 0);
      ObjectSet("SLs", OBJPROP_ARROWCODE, SYMBOL_RIGHTPRICE);
      ObjectSet("SLs", OBJPROP_COLOR, Red);
   }
   if (Trailing_type != 0) {
      for (pos_236 = 0; pos_236 < OrdersTotal(); pos_236++) {
         if (OrderSelect(pos_236, SELECT_BY_POS, MODE_TRADES)) {
            if (OrderSymbol() == Symbol() && Magic == OrderMagicNumber()) {
               cmd_96 = OrderType();
               price_64 = NormalizeDouble(OrderStopLoss(), Digits);
               price_0 = NormalizeDouble(OrderOpenPrice(), Digits);
               price_48 = price_64;
               if (cmd_96 == OP_BUY) {
                  price_188 = f0_3(1, Bid, Trailing_type);
                  if (price_188 >= price_172 + Minimum_trailing_profit * Point && price_188 > price_64 + Trailing_step * Point && (Bid - price_188) / Point > Gi_324) price_48 = price_188;
                  if (price_48 > price_64)
                     if (!OrderModify(OrderTicket(), price_0, price_48, OrderTakeProfit(), 0, White)) Print("Error ", GetLastError(), "   Trailing Modify Buy  SL ", price_64, "->", price_48);
               }
               if (cmd_96 == OP_SELL) {
                  price_188 = f0_3(-1, Ask, Trailing_type);
                  if (price_188 <= price_180 - Minimum_trailing_profit * Point && price_188 < price_64 - Trailing_step * Point || price_64 == 0.0 && (price_188 - Ask) / Point > Gi_324) price_48 = price_188;
                  if (price_48 < price_64 || price_64 == 0.0 && price_48 != 0.0)
                     if (!OrderModify(OrderTicket(), price_0, price_48, OrderTakeProfit(), 0, White)) Print("Error ", GetLastError(), "   Trailing Modify Sell  SL ", price_64, "->", price_48, "  TP ");
               }
            }
         }
      }
   }
   if (Auto_calculated_profit == 0) {
      Ld_196 = Profit_for_closing_1_direction;
      Ld_204 = Profit_for_closing_1_direction;
   } else {
      if (Ld_24 == 0.0) Ld_196 = Order_lotsize * Auto_calculated_profit * G_tickvalue_316;
      else Ld_196 = Ld_24 * Auto_calculated_profit * G_tickvalue_316;
      if (Ld_32 == 0.0) Ld_204 = Order_lotsize * Auto_calculated_profit * G_tickvalue_316;
      else Ld_204 = Ld_32 * Auto_calculated_profit * G_tickvalue_316;
      f0_5("StopProfit1", StringConcatenate("Auto Profit closing Buy ", Ld_196), 5, 0, Color_information);
      f0_5("StopProfit2", StringConcatenate("Auto Profit closing Sell ", Ld_204), 5, 0, Color_information);
   }
   if (Ld_16 > Close_loss_by_drawdown && Ld_8 > Close_loss_by_drawdown) {
      ObjectSetText("Char.op", CharToStr(251), Font_size + 2, "Wingdings", Silver);
      if (Ld_16 >= Ld_196) {
         Print("Closure of Buy on Profit ", Ld_16);
         f0_2(1);
         return;
      }
      if (Ld_8 >= Ld_204) {
         Print("Closure of Sell on Profit ", Ld_8);
         f0_2(-1);
         return;
      }
   } else {
      ObjectSetText("Char.op", CharToStr(74), Font_size + 2, "Wingdings", Red);
      if (Ld_16 + Ld_8 >= Profit_for_closing_2_directions) {
         Print("Closing all orders in 2 directions ", Ld_16 + Ld_8);
         f0_2(0);
         return;
      }
   }
   if (Ld_16 <= Loss_for_closing) {
      Print("Closure of Buy on Loss ", Ld_16);
      f0_2(1);
      return;
   }
   if (Ld_8 <= Loss_for_closing) {
      Print("Closure of Sell on Loss ", Ld_8);
      f0_2(-1);
      return;
   }
   if (Ld_16 <= Maximum_allowed_loss) {
      Comment("Do not open the Buy");
      ObjectSetText("Char.b", CharToStr(225) + CharToStr(251), Font_size, "Wingdings", Red);
   } else ObjectSetText("Char.b", CharToStr(233), Font_size, "Wingdings", Lime);
   if (Ld_8 <= Maximum_allowed_loss) {
      Comment("Do not open Sell");
      ObjectSetText("Char.s", CharToStr(226) + CharToStr(251), Font_size, "Wingdings", Red);
   } else ObjectSetText("Char.s", CharToStr(234), Font_size, "Wingdings", Lime);
   if (Li_80 == 0 || Li_84 == 0) irsi_228 = iRSI(NULL, Timeframe_indicator, RSI_Period, PRICE_CLOSE, 0);
   if (Li_88 == 0 && Ld_16 > Maximum_allowed_loss && Allow_BUY) {
      if (Li_80 == 0) {
         if (irsi_228 < Oversold_zone || (!Opening_1_order_on_indicators)) price_212 = NormalizeDouble(Ask + First_step * Point, Digits);
         else price_212 = 0;
      } else {
         price_212 = NormalizeDouble(Ask + Minimum_price_distance * Point, Digits);
         if (price_212 < NormalizeDouble(price_116 - Distance_between_orders * Point, Digits)) price_212 = NormalizeDouble(Ask + Distance_between_orders * Point, Digits);
      }
      if (Li_80 == 0 || (price_108 != 0.0 && price_212 >= NormalizeDouble(price_108 + Distance_between_orders * Point, Digits) && Open_order_on_trend) || (price_116 != 0.0 &&
         price_212 <= NormalizeDouble(price_116 - Distance_between_orders * Point, Digits)) && price_212 != 0.0) {
         if (Li_80 == 0) lots_220 = Order_lotsize;
         else lots_220 = NormalizeDouble(Order_lotsize * MathPow(Multiply_lotsize_by, Li_80) + Li_80 * Increase_lotsize_by, Round_lotsize_to_decimals);
         if (lots_220 < AccountFreeMargin() / MarketInfo(Symbol(), MODE_MARGINREQUIRED) && Li_80 > 0 || EA_makes_first_order) {
            if (f0_6()) {
               if (OrderSend(Symbol(), OP_BUYSTOP, lots_220, price_212, G_slippage_336, 0, 0, "cm_EA_TSO", Magic, 0, Blue) == -1) Print("Impossible to place a BUYSTOP order with Lot ", DoubleToStr(lots_220, 2), " Price ", price_212, " Ask ", Ask);
               else Comment("BUYSTOP order stopped since time is outside of trading hours!");
            }
         } else Comment("Impossible to set Lot ", DoubleToStr(lots_220, 2));
      }
   }
   if (Li_92 == 0 && Ld_8 > Maximum_allowed_loss && Allow_SELL) {
      if (Li_84 == 0) {
         if (irsi_228 > Overbought_zone || (!Opening_1_order_on_indicators)) price_212 = NormalizeDouble(Bid - First_step * Point, Digits);
         else price_212 = 0;
      } else {
         price_212 = NormalizeDouble(Bid - Minimum_price_distance * Point, Digits);
         if (price_212 < NormalizeDouble(price_124 + Distance_between_orders * Point, Digits)) price_212 = NormalizeDouble(Bid - Distance_between_orders * Point, Digits);
      }
      if (Li_84 == 0 || (price_132 != 0.0 && price_212 <= NormalizeDouble(price_132 - Distance_between_orders * Point, Digits) && Open_order_on_trend) || (price_124 != 0.0 &&
         price_212 >= NormalizeDouble(price_124 + Distance_between_orders * Point, Digits)) && price_212 != 0.0) {
         if (Li_84 == 0) lots_220 = Order_lotsize;
         else lots_220 = NormalizeDouble(Order_lotsize * MathPow(Multiply_lotsize_by, Li_84) + Li_84 * Increase_lotsize_by, Round_lotsize_to_decimals);
         if (lots_220 < AccountFreeMargin() / MarketInfo(Symbol(), MODE_MARGINREQUIRED) && Li_84 > 0 || EA_makes_first_order) {
            if (f0_6()) {
               if (OrderSend(Symbol(), OP_SELLSTOP, lots_220, price_212, G_slippage_336, 0, 0, "cm_EA_TSO", Magic, 0, Red) == -1) Print("Impossible to place a SELLSTOP order with Lot ", DoubleToStr(lots_220, 2), " Price ", price_212, " Bid ", Bid);
               else Comment("SLLSTOP order stopped since time is outside of trading hours!");
            }
         } else Comment("Impossible to set Lot ", DoubleToStr(lots_220, 2));
      }
   }
   ObjectSetText("Balance", StringConcatenate("Balance ", DoubleToStr(AccountBalance(), 2)), Font_size, "Arial", Color_information);
   ObjectSetText("Equity", StringConcatenate("Equity ", DoubleToStr(AccountEquity(), 2)), Font_size, "Arial", Color_information);
   ObjectSetText("FreeMargin", StringConcatenate("Free Margin ", DoubleToStr(AccountFreeMargin(), 2)), Font_size, "Arial", Color_information);
   double Ld_240 = Ld_16 + Ld_8;
   if (Ld_24 > 0.0) {
      ObjectSetText("ProfitB", StringConcatenate("Buy ", Li_80, "   Profit ", DoubleToStr(Ld_16, 2), "  Lot = ", DoubleToStr(Ld_24, 2)), Font_size, "Arial", f0_1(Ld_16 > 0.0,
         65280, 255));
   } else ObjectSetText("ProfitB", "", Font_size, "Arial", Gray);
   if (Ld_32 > 0.0) {
      ObjectSetText("ProfitS", StringConcatenate("Sell ", Li_84, "   Profit ", DoubleToStr(Ld_8, 2), "  Lot = ", DoubleToStr(Ld_32, 2)), Font_size, "Arial", f0_1(Ld_8 > 0.0,
         65280, 255));
   } else ObjectSetText("ProfitS", "", Font_size, "Arial", Gray);
   if (Ld_32 + Ld_24 > 0.0) ObjectSetText("Profit", StringConcatenate("Profit All ", DoubleToStr(Ld_240, 2)), Font_size, "Arial", f0_1(Ld_240 >= 0.0, 32768, 255));
   else ObjectSetText("Profit", "", Font_size, "Arial", Gray);
   if (price_140 != 0.0 && Allow_BUY) {
      if (Li_80 == 0) price_212 = NormalizeDouble(Ask + First_step * Point, Digits);
      else price_212 = NormalizeDouble(Ask + Minimum_price_distance * Point, Digits);
      if (NormalizeDouble(price_140 - Move_step * Point, Digits) > price_212 && price_212 <= NormalizeDouble(price_116 - Distance_between_orders * Point, Digits) || price_116 == 0.0 ||
         Open_order_on_trend && Li_80 == 0 || price_212 >= NormalizeDouble(price_108 + Distance_between_orders * Point, Digits) || price_212 <= NormalizeDouble(price_116 - Distance_between_orders * Point,
         Digits)) {
         if (!OrderModify(ticket_100, price_212, 0, 0, 0, White)) Print("Error ", GetLastError(), "   Order Modify Buy   OOP ", price_140, "->", price_212);
         else Print("Order Buy Modify   OOP ", price_0, "->", price_212);
      }
   }
   if (price_148 != 0.0 && Allow_SELL) {
      if (Li_84 == 0) price_212 = NormalizeDouble(Bid - First_step * Point, Digits);
      else price_212 = NormalizeDouble(Bid - Minimum_price_distance * Point, Digits);
      if (NormalizeDouble(price_148 + Move_step * Point, Digits) < price_212 && price_212 >= NormalizeDouble(price_124 + Distance_between_orders * Point, Digits) || price_124 == 0.0 ||
         Open_order_on_trend && Li_84 == 0 || price_212 <= NormalizeDouble(price_132 - Distance_between_orders * Point, Digits) || price_212 >= NormalizeDouble(price_124 +
         Distance_between_orders * Point, Digits)) {
         if (!OrderModify(ticket_104, price_212, 0, 0, 0, White)) Print("Error ", GetLastError(), "   Order Modify Sell   OOP ", price_148, "->", price_212);
         else Print("Order Sell Modify   OOP ", price_0, "->", price_212);
      }
   }
   return (0);
}

// 441F2875E7D7BD4233BE798272C8614E
int f0_2(int Ai_0) {
   int error_4;
   int Li_8;
   int cmd_12;
   int count_16;
   bool Li_20 = TRUE;
   while (true) {
      for (int pos_24 = OrdersTotal() - 1; pos_24 >= 0; pos_24--) {
         if (OrderSelect(pos_24, SELECT_BY_POS)) {
            if (OrderSymbol() == Symbol() && OrderMagicNumber() == Magic) {
               cmd_12 = OrderType();
               if (cmd_12 == OP_BUY && Ai_0 == 1 || Ai_0 == 0) {
                  Li_20 = OrderClose(OrderTicket(), OrderLots(), NormalizeDouble(Bid, Digits), G_slippage_336, Blue);
                  if (Li_20) Comment("Closed order N ", OrderTicket(), "  profit ", OrderProfit(), "     ", TimeToStr(TimeCurrent(), TIME_SECONDS));
               }
               if (cmd_12 == OP_SELL && Ai_0 == -1 || Ai_0 == 0) {
                  Li_20 = OrderClose(OrderTicket(), OrderLots(), NormalizeDouble(Ask, Digits), G_slippage_336, Red);
                  if (Li_20) Comment("Closed order N ", OrderTicket(), "  profit ", OrderProfit(), "     ", TimeToStr(TimeCurrent(), TIME_SECONDS));
               }
               if (cmd_12 == OP_BUYSTOP && Ai_0 == 1 || Ai_0 == 0) Li_20 = OrderDelete(OrderTicket());
               if (cmd_12 == OP_SELLSTOP && Ai_0 == -1 || Ai_0 == 0) Li_20 = OrderDelete(OrderTicket());
               if (!Li_20) {
                  error_4 = GetLastError();
                  if (error_4 >= 2/* COMMON_ERROR */) {
                     if (error_4 == 129/* INVALID_PRICE */) {
                        Comment("Wrong price ", TimeToStr(TimeCurrent(), TIME_SECONDS));
                        RefreshRates();
                        continue;
                     }
                     if (error_4 == 146/* TRADE_CONTEXT_BUSY */) {
                        if (!(IsTradeContextBusy())) continue;
                        Sleep(2000);
                        continue;
                     }
                     Comment("Error ", error_4, " closing of the order N ", OrderTicket(), "     ", TimeToStr(TimeCurrent(), TIME_SECONDS));
                  }
               }
            }
         }
      }
      count_16 = 0;
      for (pos_24 = 0; pos_24 < OrdersTotal(); pos_24++) {
         if (OrderSelect(pos_24, SELECT_BY_POS)) {
            if (OrderSymbol() == Symbol() && OrderMagicNumber() == Magic) {
               cmd_12 = OrderType();
               if (cmd_12 == OP_BUYSTOP || cmd_12 == OP_BUY && Ai_0 == 1 || Ai_0 == 0) count_16++;
               if (cmd_12 == OP_SELLSTOP || cmd_12 == OP_SELL && Ai_0 == -1 || Ai_0 == 0) count_16++;
            }
         }
      }
      if (count_16 == 0) break;
      Li_8++;
      if (Li_8 > 10) {
         Alert(Symbol(), " Failed to close all trades, there are still ", count_16);
         return (0);
      }
      Sleep(1000);
      RefreshRates();
   }
   return (1);
}

// 3B657219E43D9F65E0D9ABD6723021E4
int f0_1(bool Ai_0, int Ai_4, int Ai_8) {
   if (Ai_0) return (Ai_4);
   return (Ai_8);
}

// 8B73C0300B4783F354728356BF7636BE
double f0_3(int Ai_0, double Ad_4, double A_pips_12) {
   double price_20 = 0;
   if (A_pips_12 > 2.0) {
      if (Ai_0 == 1) price_20 = NormalizeDouble(Ad_4 - A_pips_12 * Point, Digits);
      else price_20 = NormalizeDouble(Ad_4 + A_pips_12 * Point, Digits);
   } else {
      if (A_pips_12 == 2.0) {
         if (Ai_0 == 1) {
            for (int Li_28 = 1; Li_28 < 100; Li_28++) {
               price_20 = iFractals(Symbol(), Timeframe_fractals_or_candles, MODE_LOWER, Li_28);
               if (price_20 != 0.0) {
                  price_20 -= NormalizeDouble(Padding_by_fractals_or_candles * Point, Digits);
                  if (Ad_4 - Gi_324 * Point > price_20) break;
               } else price_20 = 0;
            }
            ObjectDelete("FR Buy");
            ObjectCreate("FR Buy", OBJ_ARROW, 0, Time[Li_28], price_20 + Point, 0, 0, 0, 0);
            ObjectSet("FR Buy", OBJPROP_ARROWCODE, 218);
            ObjectSet("FR Buy", OBJPROP_COLOR, Red);
         }
         if (Ai_0 == -1) {
            for (int Li_32 = 1; Li_32 < 100; Li_32++) {
               price_20 = iFractals(Symbol(), Timeframe_fractals_or_candles, MODE_UPPER, Li_32);
               if (price_20 != 0.0) {
                  price_20 += NormalizeDouble(Padding_by_fractals_or_candles * Point, Digits);
                  if (Ad_4 + Gi_324 * Point < price_20) break;
               } else price_20 = 0;
            }
            ObjectDelete("FR Sell");
            ObjectCreate("FR Sell", OBJ_ARROW, 0, Time[Li_32], price_20, 0, 0, 0, 0);
            ObjectSet("FR Sell", OBJPROP_ARROWCODE, 217);
            ObjectSet("FR Sell", OBJPROP_COLOR, Red);
         }
      }
      if (A_pips_12 == 1.0) {
         if (Ai_0 == 1) {
            for (Li_28 = 1; Li_28 < 500; Li_28++) {
               price_20 = NormalizeDouble(iLow(Symbol(), Timeframe_fractals_or_candles, Li_28) - Padding_by_fractals_or_candles * Point, Digits);
               if (price_20 != 0.0) {
                  if (Ad_4 - Gi_324 * Point > price_20) break;
                  price_20 = 0;
               }
            }
            ObjectDelete("FR Buy");
            ObjectCreate("FR Buy", OBJ_ARROW, 0, iTime(Symbol(), Timeframe_fractals_or_candles, Li_28), price_20 + Point, 0, 0, 0, 0);
            ObjectSet("FR Buy", OBJPROP_ARROWCODE, 159);
            ObjectSet("FR Buy", OBJPROP_COLOR, Red);
         }
         if (Ai_0 == -1) {
            for (Li_32 = 1; Li_32 < 500; Li_32++) {
               price_20 = NormalizeDouble(iHigh(Symbol(), Timeframe_fractals_or_candles, Li_32) + Padding_by_fractals_or_candles * Point, Digits);
               if (price_20 != 0.0) {
                  if (Ad_4 + Gi_324 * Point < price_20) break;
                  price_20 = 0;
               }
            }
            ObjectDelete("FR Sell");
            ObjectCreate("FR Sell", OBJ_ARROW, 0, iTime(Symbol(), Timeframe_fractals_or_candles, Li_32), price_20, 0, 0, 0, 0);
            ObjectSet("FR Sell", OBJPROP_ARROWCODE, 159);
            ObjectSet("FR Sell", OBJPROP_COLOR, Red);
         }
      }
   }
   if (Ai_0 == 1) {
      if (price_20 != 0.0) {
         ObjectDelete("SL Buy");
         ObjectCreate("SL Buy", OBJ_ARROW, 0, Time[0] + 60 * Period(), price_20, 0, 0, 0, 0);
         ObjectSet("SL Buy", OBJPROP_ARROWCODE, SYMBOL_RIGHTPRICE);
         ObjectSet("SL Buy", OBJPROP_COLOR, Blue);
      }
      if (Gi_324 > 0) {
         ObjectDelete("STOPLEVEL-");
         ObjectCreate("STOPLEVEL-", OBJ_ARROW, 0, Time[0] + 60 * Period(), Ad_4 - Gi_324 * Point, 0, 0, 0, 0);
         ObjectSet("STOPLEVEL-", OBJPROP_ARROWCODE, 4);
         ObjectSet("STOPLEVEL-", OBJPROP_COLOR, Blue);
      }
   }
   if (Ai_0 == -1) {
      if (price_20 != 0.0) {
         ObjectDelete("SL Sell");
         ObjectCreate("SL Sell", OBJ_ARROW, 0, Time[0] + 60 * Period(), price_20, 0, 0, 0, 0);
         ObjectSet("SL Sell", OBJPROP_ARROWCODE, SYMBOL_RIGHTPRICE);
         ObjectSet("SL Sell", OBJPROP_COLOR, Pink);
      }
      if (Gi_324 > 0) {
         ObjectDelete("STOPLEVEL+");
         ObjectCreate("STOPLEVEL+", OBJ_ARROW, 0, Time[0] + 60 * Period(), Ad_4 + Gi_324 * Point, 0, 0, 0, 0);
         ObjectSet("STOPLEVEL+", OBJPROP_ARROWCODE, 4);
         ObjectSet("STOPLEVEL+", OBJPROP_COLOR, Pink);
      }
   }
   return (price_20);
}

// 3A62B06A167CFF5D9B2988F1B53DA68C
int f0_0(int Ai_0) {
   if (Ai_0 > 43200) return (0);
   if (Ai_0 > 10080) return (43200);
   if (Ai_0 > 1440) return (10080);
   if (Ai_0 > 240) return (1440);
   if (Ai_0 > 60) return (240);
   if (Ai_0 > 30) return (60);
   if (Ai_0 > 15) return (30);
   if (Ai_0 > 5) return (15);
   if (Ai_0 > 1) return (5);
   if (Ai_0 == 1) return (1);
   if (Ai_0 == 0) return (Period());
   return (0);
}

// 9994BE04E21FE0D7130FAFE36FD7D8B4
string f0_4(int Ai_0) {
   if (Ai_0 == 1) return ("M1");
   if (Ai_0 == 5) return ("M5");
   if (Ai_0 == 15) return ("M15");
   if (Ai_0 == 30) return ("M30");
   if (Ai_0 == 60) return ("H1");
   if (Ai_0 == 240) return ("H4");
   if (Ai_0 == 1440) return ("D1");
   if (Ai_0 == 10080) return ("W1");
   if (Ai_0 == 43200) return ("MN1");
   return ("ошибка периода");
}

// CCCC0B710200C5F727F28B5E2B990B7B
void f0_5(string A_name_0, string A_text_8, int A_x_16, int A_y_20, color A_color_24) {
   if (ObjectFind(A_name_0) == -1) {
      ObjectCreate(A_name_0, OBJ_LABEL, 0, 0, 0);
      ObjectSet(A_name_0, OBJPROP_CORNER, 1);
      ObjectSet(A_name_0, OBJPROP_XDISTANCE, A_x_16);
      ObjectSet(A_name_0, OBJPROP_YDISTANCE, A_y_20);
   }
   ObjectSetText(A_name_0, A_text_8, Font_size, "Arial", A_color_24);
}

// F6690C448450A2C90FBFA7DD781BE412
int f0_6() {
   int hour_0 = TimeHour(TimeCurrent());
   if (StartHour == 0) StartHour = 24;
   if (EndHour == 0) EndHour = 24;
   if (hour_0 == 0) hour_0 = 24;
   if (StartHour < EndHour)
      if (hour_0 < StartHour || hour_0 >= EndHour) return (0);
   if (StartHour > EndHour)
      if (hour_0 < StartHour && hour_0 >= EndHour) return (0);
   return (1);
}
