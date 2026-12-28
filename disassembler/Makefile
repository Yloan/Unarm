CC      ?= cc
CFLAGS  := -std=c11 -Wall -Wextra -Wpedantic -Iinclude -fPIC -MMD -MP
LDFLAGS :=

ifeq ($(DEBUG),1)
  CFLAGS  += -O0 -g3 -fsanitize=address,undefined -fno-omit-frame-pointer
  LDFLAGS += -fsanitize=address,undefined
else
  CFLAGS  += -O2 -g
endif

UNAME_S := $(shell uname -s)
ifeq ($(UNAME_S),Darwin)
  LIB_EXT     := dylib
  LIB_LDFLAGS := -dynamiclib -install_name @rpath/libaarch64.dylib
else
  LIB_EXT     := so
  LIB_LDFLAGS := -shared
endif

BUILD  := build
LIB    := $(BUILD)/libaarch64.$(LIB_EXT)
CLI    := $(BUILD)/aa64-cli
TEST   := $(BUILD)/test_decode
SAMPLE := ../samples/hello_aarch64.elf

LIB_SRCS := $(filter-out src/main.c,$(wildcard src/*.c))
LIB_OBJS := $(LIB_SRCS:src/%.c=$(BUILD)/%.o)

.PHONY: all lib cli test clean

all: lib cli test

lib: $(LIB)
cli: $(CLI)

$(BUILD):
	mkdir -p $@

$(BUILD)/%.o: src/%.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(LIB): $(LIB_OBJS)
	$(CC) $(LIB_LDFLAGS) $(LDFLAGS) -o $@ $^


$(CLI): src/main.c $(LIB_OBJS) | $(BUILD)
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $^

$(TEST): tests/test_decode.c $(LIB_OBJS) | $(BUILD)
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $^

test: $(TEST)
	./$(TEST) $(SAMPLE)

clean:
	rm -rf $(BUILD)

-include $(LIB_OBJS:.o=.d)
